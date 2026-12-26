"""Config Management - credentials are hashed, never stored in plaintext."""
import copy
import hashlib
import hmac
import json
import secrets
import string
from pathlib import Path

from .atomic import FileLock, atomic_write_text

# PBKDF2 parameters
_HASH_NAME = "sha256"
_ITERATIONS = 200_000
_SALT_BYTES = 16

# Fast Mode budgets, straight from docs/fast-mode-spec.md §2 (the owner's
# "first output under 2000 seconds" directive). This dict is the SINGLE
# SOURCE for those numbers: the chat UI reads them through /api/chat-history
# (no hardcoded seconds in any template), and engine/lib's Budget object
# (agent A's FA) binds to the same keys. Changing a budget here changes it
# everywhere -- a number that lives in two places is already a lie.
#
# Stage keys match the job kinds the UI's stage bar tracks. The spec's rows
# map onto them like this:
#   proposal  = spec row 2 (quick proposal, one call)            -> 180s
#   blueprint = spec row 3 (single-call ISA map, <=12 units)     -> 420s
#   build     = spec row 4 (compile+assemble+execute, all local) ->  90s
#   install   = spec rows 5+6 (build+publish without venv/npm,   -> 960s
#               plus the capped runtime agent: 720 + 240)
#   edit      = spec row 7 (the chat edit loop: <=2 calls)       -> 120s
#   compile   = kept for the stage node that has no job of its own
# "intake" (60s) is interactive chat, not a job, so the bar never runs it.
FAST_MODE_DEFAULTS = {
    "default_depth": "quick",
    "stage_budgets": {
        "proposal": 180,
        "blueprint": 420,
        "compile": 90,
        "build": 90,
        "install": 960,
        "edit": 120,
    },
    "total_seconds": 2000,
    "max_calls": 17,
}

# A real PBKDF2 hash, computed lazily once, to burn time against: a wrong
# username must cost the same as a wrong password, or the response timing
# itself answers "is this the username?" (T5.2).
_DUMMY_HASH: str | None = None


def _dummy_hash() -> str:
    global _DUMMY_HASH
    if _DUMMY_HASH is None:
        _DUMMY_HASH = Config.hash_password("timing-equalizer")
    return _DUMMY_HASH


class Config:
    """Central configuration stored in ~/.lazarus/config.json"""

    # CORE-PERSIST-003: the config carries the provider API key, the session
    # secret_key and the password hash -- and so do its recovery artifacts
    # (the quarantine backup, a stray temp). The same 0700/0600 policy
    # CORE-PERSIST-001 gave memory applies here, independent of the umask.
    _PRIVATE_DIR_MODE = 0o700
    _PRIVATE_FILE_MODE = 0o600

    def __init__(self):
        self.base_dir = Path.home() / ".lazarus"
        self.config_file = self.base_dir / "config.json"
        self.output_dir = self.base_dir / "output"
        # The whole load-migrate-save cycle is one read-modify-write: two
        # processes building a Config at the same moment used to race and
        # one of them lost its change even when neither crashed.
        self._lock = FileLock(self.config_file)
        with self._lock:
            self.data = self._load()
            self._migrate()
            self._harden_private_state()

    # ===== load / save =====

    def _load(self):
        if self.config_file.exists():
            try:
                data = json.loads(self.config_file.read_text("utf-8"))
            except (json.JSONDecodeError, OSError):
                data = None
            # CORE-PERSIST-004: JSON that parses but is not an object
            # (`config.json == []`, `null`, a bare string) used to sail
            # through into _migrate and die on the first .get -- startup
            # died with it, since create_app builds a Config immediately.
            # Same recovery contract as the syntactic case: quarantine the
            # bytes, come back as first run, let the operator restore.
            if not isinstance(data, dict):
                self._quarantine()
                return self._first_run_data()
            return data
        return self._first_run_data()

    def _quarantine(self):
        """Keep the unreadable/incompatible bytes beside the live file.

        A corrupt config is the operator's document until proven otherwise;
        the `.broken` copy is what makes the fallback recoverable instead
        of a silent reset. CORE-PERSIST-003: `write_text` used to land the
        backup at the umask's mercy -- 0644 with the API key and the session
        secret inside. `atomic_write_text` builds the file 0600 in a temp
        and carries the mode across the replace, so the predictable name is
        private from the first moment it exists.
        """
        try:
            backup = self.config_file.with_suffix(".json.broken")
            atomic_write_text(
                backup, self.config_file.read_text("utf-8"))
        except OSError:
            pass

    def _harden_private_state(self):
        """CORE-PERSIST-003: enforce the private modes on what's on disk.

        The quarantine backup and any stray temp are written safely now,
        but artifacts an older version left behind may exist with weak
        modes -- a 0644 `.broken` or temp carries the secrets of whatever
        config preceded the upgrade. chmod is also what fixes the
        directory when Config, not Memory, creates it first (mkdir's mode
        argument is masked by the umask; the explicit chmod is not).
        Failures are tolerated: a filesystem that refuses chmod still gets
        the creation-time 0600 from atomic_write_text.
        """
        try:
            self.base_dir.mkdir(parents=True, exist_ok=True,
                                mode=self._PRIVATE_DIR_MODE)
            self.base_dir.chmod(self._PRIVATE_DIR_MODE)
        except OSError:
            pass
        for path in [self.config_file,
                     self.config_file.with_suffix(".json.broken"),
                     *self.base_dir.glob("config.json.tmp*")]:
            try:
                if path.is_file():
                    path.chmod(self._PRIVATE_FILE_MODE)
            except OSError:
                continue

    def _first_run_data(self):
        username = self._gen_username()
        password = self._gen_password()
        data = {
            "username": username,
            "password_hash": self.hash_password(password),
            "secret_key": secrets.token_hex(32),
            "domain": "",
            "api": {"url": "", "key": "", "model": "mimo-v2.5-free"},
            "models": [],
            "trust_proxy": False,
            # WEBCLI-03: the peers allowed to speak for a client through
            # X-Forwarded-For while `trust_proxy` is on. Loopback by default
            # -- a reverse proxy on the same host. IPs or CIDRs; any peer
            # outside this list is throttled by its own socket address no
            # matter what its header claims.
            "trusted_proxies": ["127.0.0.1", "::1"],
            # WEBCLI-07: a deployment behind a reverse proxy names its own
            # canonical origins here (https included). Empty means the
            # automatic localhost/LAN heuristics. Values validate as
            # scheme://host[:port]; junk degrades to empty in the web layer.
            "public_admin_origin": "",
            "public_output_origin": "",
            # "quick" is the default depth: a build that answers in minutes and
            # can be repeated is what keeps a user in the loop at all. "standard"
            # (React frontend, npm, the full profile) is the deliberate upgrade,
            # chosen in settings -- not a 2-6 hour surprise on the first try.
            "build_depth": "quick",
            # AI-Studio shape: in quick mode a brief goes straight to a live
            # site -- proposal, blueprint, compile, build and serve in one
            # job, no "yes" gates in between. Turn it off to walk the
            # proposal/blueprint/program reviews one by one instead.
            "quick_one_shot": True,
            # deepcopy, not dict(): FAST_MODE_DEFAULTS nests a budgets dict,
            # and a shallow copy would share that dict between every Config
            # instance and the module global -- one tuned budget silently
            # re-tuning all of them.
            "fast_mode": copy.deepcopy(FAST_MODE_DEFAULTS),
            "is_first_run": True,
        }
        # Plaintext is kept ONLY in memory for this process so __main__ can
        # print it once. It is never written to disk.
        self.generated_password = password
        return data

    def _migrate(self):
        """Upgrade older configs (plaintext password, missing secret key)."""
        changed = False

        # CORE-PERSIST-004: validate the sensitive containers before any
        # consumer reaches into them. A config that is a dict at the root
        # can still carry `api: "x"` or `models: "x"` from a bad restore or
        # a hand edit -- every endpoint that calls .get on those used to
        # 500 on sight.
        if not isinstance(self.data.get("api"), dict):
            self.data["api"] = {
                "url": "", "key": "", "model": "mimo-v2.5-free"}
            changed = True
        models = self.data.get("models")
        if not isinstance(models, list):
            self.data["models"] = []
            changed = True
        else:
            clean_models = [m for m in models if isinstance(m, dict)]
            if len(clean_models) != len(models):
                self.data["models"] = clean_models
                changed = True
        if not isinstance(self.data.get("trust_proxy"), bool):
            self.data["trust_proxy"] = bool(self.data.get("trust_proxy"))
            changed = True

        # Old versions stored the password in plaintext.
        if "password" in self.data:
            plain = self.data.pop("password")
            if plain and not self.data.get("password_hash"):
                self.data["password_hash"] = self.hash_password(plain)
            changed = True

        # Old versions stored a setup hash of username:password.
        if "setup_hash" in self.data:
            self.data.pop("setup_hash")
            changed = True

        if not self.data.get("secret_key"):
            self.data["secret_key"] = secrets.token_hex(32)
            changed = True

        self.data.setdefault("api", {"url": "", "key": "", "model": "mimo-v2.5-free"})
        self.data.setdefault("models", [])
        # Destinations an API key may be sent to, beyond the strict defaults
        # (https must resolve to a public address, plain http is loopback-only
        # unless named here). Hosts on this list are operator-vouched: they
        # may also receive keys over plain http (a LAN provider, say) and skip
        # the public-IP resolution check. Empty means "no shortcuts" -- NOT
        # "any https host". Read by web.app._key_destination_error.
        self.data.setdefault("api_url_allowlist", [])
        self.data.setdefault("domain", "")
        self.data.setdefault("trust_proxy", False)
        self.data.setdefault("build_depth", "quick")
        self.data.setdefault("quick_one_shot", True)
        # Fast Mode: fill missing keys individually so a config written by an
        # older version picks up new budget entries without losing ones the
        # operator has already tuned.
        fm = self.data.get("fast_mode")
        if not isinstance(fm, dict):
            fm = {}
            self.data["fast_mode"] = fm
            changed = True
        for key, value in FAST_MODE_DEFAULTS.items():
            fm.setdefault(key,
                          copy.deepcopy(value) if isinstance(value, (dict, list))
                          else value)
        # ... and validate the one nested table the UI reads per request:
        # a hand-edited `stage_budgets: "x"` turned every chat-history
        # render into a 500.
        if not isinstance(fm.get("stage_budgets"), dict):
            fm["stage_budgets"] = copy.deepcopy(
                FAST_MODE_DEFAULTS["stage_budgets"])
            changed = True
        self.data.setdefault("is_first_run", False)

        # Older versions never cleared is_first_run after setup. If the username
        # is no longer a generated one, setup clearly already happened — leaving
        # the flag set would send the user to a setup page asking for generated
        # credentials that no longer exist, locking them out.
        if (self.data.get("is_first_run")
                and self.data.get("password_hash")
                and not str(self.data.get("username", "")).startswith("usr_")):
            self.data["is_first_run"] = False
            changed = True

        if changed:
            self.save()

    def save(self):
        self.base_dir.mkdir(parents=True, exist_ok=True)
        with self._lock:
            # Unique 0600 temp + replace, under the cross-process lock
            # (CORE-PERSIST-002): no fixed `.json.tmp` to collide on, and
            # the config is private from the moment it exists.
            atomic_write_text(
                self.config_file,
                json.dumps(self.data, indent=2, ensure_ascii=False),
            )
            try:
                self.config_file.chmod(0o600)
            except OSError:
                pass

    # ===== auth =====

    def login(self, username, password):
        """
        Verify credentials, without a timing tell.

        A wrong username used to return before any PBKDF2 ran, so the request
        latency said "that username exists" for free. Now a miss burns one
        PBKDF2 of its own against a dummy hash -- the cost is the same either
        way, and only the correct-username path verifies for real.
        """
        if not username or not password:
            return False
        user_ok = hmac.compare_digest(str(username),
                                      str(self.data.get("username", "")))
        if user_ok:
            return self.verify_password(password)
        self._burn_password_timing(password)
        return False

    @staticmethod
    def _burn_password_timing(password):
        """Spend one real PBKDF2 on `password`, matched to the stored cost."""
        try:
            algo, iterations, salt_hex, _ = _dummy_hash().split("$")
            hashlib.pbkdf2_hmac(algo, password.encode(),
                                bytes.fromhex(salt_hex), int(iterations))
        except (ValueError, AttributeError):
            pass

    def verify_password(self, password):
        stored = self.data.get("password_hash", "")
        try:
            algo, iterations, salt_hex, digest_hex = stored.split("$")
            iterations = int(iterations)
        except (ValueError, AttributeError):
            return False
        candidate = hashlib.pbkdf2_hmac(
            algo, password.encode(), bytes.fromhex(salt_hex), iterations
        ).hex()
        return hmac.compare_digest(candidate, digest_hex)

    def set_password(self, password):
        self.data["password_hash"] = self.hash_password(password)
        self.save()

    # ===== credential epoch (WEBCLI-05) =====

    def credential_epoch(self) -> int:
        """
        The server-side revocation counter for sessions.

        A session records the epoch it was minted under; a request whose
        session stamps an older one is dead. Stored in the config file, so
        the revocation survives a restart instead of living only in the
        process that performed it.
        """
        return int(self.data.get("credential_epoch", 0))

    def bump_credential_epoch(self) -> int:
        """Revoke every session minted under an older epoch. Persists."""
        self.data["credential_epoch"] = self.credential_epoch() + 1
        self.save()
        return self.data["credential_epoch"]

    def rotate_secret_key(self) -> str:
        """
        Re-key the session signer.

        Every cookie signed with the previous key now fails its signature
        and reads as an empty session -- cryptographic revocation for the
        stolen-cookie case, stronger than any check the app can run. The
        new key is persisted, so a restart keeps the revocation.
        """
        self.data["secret_key"] = secrets.token_hex(32)
        self.save()
        return self.data["secret_key"]

    def complete_setup(self, new_username, new_password):
        """Called after first-time setup is verified."""
        self.data["username"] = new_username
        self.data["password_hash"] = self.hash_password(new_password)
        self.data["is_first_run"] = False
        self.save()

    @staticmethod
    def hash_password(password):
        salt = secrets.token_bytes(_SALT_BYTES)
        digest = hashlib.pbkdf2_hmac(
            _HASH_NAME, password.encode(), salt, _ITERATIONS
        ).hex()
        return f"{_HASH_NAME}${_ITERATIONS}${salt.hex()}${digest}"

    # ===== models =====

    def add_model(self, name, url, key):
        self.data.setdefault("models", []).append(
            {"name": name, "url": url, "key": key}
        )
        self.save()

    def remove_model(self, index):
        models = self.data.get("models", [])
        if 0 <= index < len(models):
            models.pop(index)
            self.save()

    # ===== template-safe view =====

    def public_data(self):
        """Config without secrets that must never reach a template/response."""
        safe = {k: v for k, v in self.data.items()
                if k not in ("password_hash", "secret_key")}
        # Also redact the nested api.key if present
        if "api" in safe and isinstance(safe["api"], dict):
            safe["api"] = {k: v for k, v in safe["api"].items() if k != "key"}
        # Saved model keys are secrets in exactly the same sense as api.key --
        # one provider credential per saved entry. `public_data` feeds four
        # templates; redacting only the active key would still hand every
        # stored key to whatever renders (or logs) the context.
        if isinstance(safe.get("models"), list):
            safe["models"] = [
                {k: v for k, v in m.items() if k != "key"}
                if isinstance(m, dict) else m
                for m in safe["models"]
            ]
        return safe

    # ===== generators =====

    @staticmethod
    def _gen_username():
        chars = string.ascii_letters + string.digits
        return "usr_" + "".join(secrets.choice(chars) for _ in range(10))

    @staticmethod
    def _gen_password():
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
        chars = [
            secrets.choice(string.ascii_uppercase),
            secrets.choice(string.ascii_lowercase),
            secrets.choice(string.digits),
            secrets.choice("!@#$%^&*"),
        ]
        chars += [secrets.choice(alphabet) for _ in range(16)]
        rng = secrets.SystemRandom()
        rng.shuffle(chars)
        return "".join(chars)
