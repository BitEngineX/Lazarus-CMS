# Bundled fonts

All three families ship under the SIL Open Font License 1.1 (OFL.txt permits
redistribution; the license text lives with each upstream project). They are
variable fonts -- one file per family covers every weight the UI uses.

| File | Family | Upstream | License |
|------|--------|----------|---------|
| `SpaceGrotesk-Variable.ttf` | Space Grotesk | github.com/floriankarsten/space-grotesk (via google/fonts/ofl/spacegrotesk) | OFL 1.1 |
| `Vazirmatn-Variable.ttf` | Vazirmatn | github.com/rastikerdar/vazirmatn (`fonts/variable`) | OFL 1.1 |
| `JetBrainsMono-Variable.woff2` | JetBrains Mono | github.com/JetBrains/JetBrainsMono (`fonts/webfonts`) | OFL 1.1 |

`fonts.css` is the only file that references them. No template may load a
font from a remote host again -- that is the whole point of this directory
(T5.8): a page that phones fonts.googleapis.com hands the visitor's IP and
every page view to a third party, on an app that promises the opposite.
