"""
The reference ROM: a small, complete, valid blueprint, written by hand.

The compiler cannot be developed against the blueprints we have. The free-tier
quota died at stage 4, so `test_output/blueprint_01.json` carries classes but no
tables, no endpoints, no screens and no use cases - a compiler run over it
exercises perhaps a third of the instruction selectors and none of the
interesting ones. Waiting for the quota to reset would mean waiting to find out
whether any of this works.

So this module hard-codes a design instead: a two-module blog, twenty classes,
four tables, thirteen endpoints, four screens, one use case. It is deliberately
boring. Its whole job is to be *complete* - every field a validator looks at is
filled in with something real, so `validate()` returns zero errors and the
compiler sees the same shape a finished live build would produce.

Three things in it are there on purpose rather than by accident:

  Two dependency cycles.  `Post` and `Comment` point at each other through
  `relationships`, which makes their two `EMIT_MODEL` instructions mutually
  dependent. `PostService` and `CommentService` call each other's methods, which
  does the same to their two `EMIT_SERVICE` instructions. One cycle in the data
  section and one in the backend section, so the breaker has to work twice, in
  two different selectors, rather than getting lucky once.

  Inheritance.  Four repositories extend `BaseRepository`. This is the case the
  whole design exists for: the model never sees the conversation, so if the
  parent is not named in the prompt the child is generated with no parent at
  all. The compiler must put `rom:class.BaseRepository` in the child's reads,
  and the test must be able to see that it did.

  Deliberate gaps.  `Post` and `Category` get full CRUD endpoints; `Comment` and
  `Account` do not. So the admin section has two entities it can cover from the
  blueprint and two it has to synthesize, and `program.gaps` should say so
  instead of the omission passing quietly.

The stack is declared as PostgreSQL and Next.js, which the target profile
overrules. That is also on purpose - it is the stack-conflict path, and
`program.overrides` should come out non-empty.
"""

from __future__ import annotations

import copy
import json
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


# ────────────────────────────── small builders ──────────────────────────────
#
# The validators want every method to carry a full contract, and a full contract
# written out as a literal is nine lines of punctuation for one method. These
# three helpers make a class definition read like the design it describes.


def _p(name: str, type_: str, description: str, *,
       required: bool = True, default=None) -> dict:
    """One method input."""
    return {"name": name, "type": type_, "description": description,
            "required": required, "default": default}


def _m(name: str, description: str, *, inputs=(), output=("void", ""),
       calls=(), raises=(), pre=(), post=(), effects=(),
       static: bool = False, visibility: str = "public") -> dict:
    """One method with its contract."""
    return {
        "name": name,
        "visibility": visibility,
        "is_static": static,
        "description": description,
        "inputs": list(inputs),
        "output": {"type": output[0], "description": output[1]},
        "raises": [{"type": t, "when": w} for t, w in raises],
        "preconditions": list(pre),
        "postconditions": list(post),
        "side_effects": list(effects),
        "calls": list(calls),
    }


def _a(name: str, type_: str, description: str, *,
       nullable: bool = False, constraints=(), default=None) -> dict:
    """One attribute."""
    return {"name": name, "type": type_, "visibility": "private",
            "description": description, "nullable": nullable,
            "default": default, "constraints": list(constraints)}


def _r(kind: str, target: str, multiplicity: str, description: str) -> dict:
    """One relationship."""
    return {"kind": kind, "target": target,
            "multiplicity": multiplicity, "description": description}


def _c(class_id: str, module: str, layer: str, stereotype: str, purpose: str, *,
       extends=None, attributes=(), relationships=(), methods=()) -> dict:
    """One class."""
    return {
        "id": class_id,
        "name": class_id,
        "module": module,
        "layer": layer,
        "stereotype": stereotype,
        "purpose": purpose,
        "extends": extends,
        "implements": [],
        "attributes": list(attributes),
        "relationships": list(relationships),
        "methods": list(methods),
    }


def _col(name: str, sql_type: str, description: str, *, pk: bool = False,
         nullable: bool = False, unique: bool = False, default=None) -> dict:
    """One table column."""
    return {"name": name, "sql_type": sql_type, "nullable": nullable,
            "primary_key": pk, "unique": unique, "default": default,
            "description": description}


# ───────────────────────────── design context ─────────────────────────────


_CONTEXT = {
    "project_name": "Quill",
    "project_type": "blog",
    "one_liner": "A single-author blog with a full admin panel for posts, "
                 "categories and comment moderation.",
    # Declared against a stack the target profile does not implement. The
    # compiler is required to overrule this and to say that it did.
    "stack": {
        "frontend": "Next.js",
        "backend": "Node.js",
        "database": "PostgreSQL",
        "hosting": "Vercel",
    },
    "actors": [
        {"id": "visitor", "name": "Visitor",
         "description": "A reader who browses published posts and leaves "
                        "comments without holding an account."},
        {"id": "admin", "name": "Administrator",
         "description": "The author and owner, who writes posts and moderates "
                        "comments through the admin panel."},
    ],
    "capabilities": [
        {"id": "cap_browse", "actor": "visitor",
         "statement": "Browse published posts and filter them by category",
         "source_ids": ["fr1"]},
        {"id": "cap_comment", "actor": "visitor",
         "statement": "Leave a comment on a published post",
         "source_ids": ["fr2"]},
        {"id": "cap_write", "actor": "admin",
         "statement": "Write, edit and publish posts",
         "source_ids": ["fr3"]},
        {"id": "cap_moderate", "actor": "admin",
         "statement": "Approve or reject comments before they appear",
         "source_ids": ["fr4"]},
        {"id": "cap_organise", "actor": "admin",
         "statement": "Organise posts into categories",
         "source_ids": ["fr5"]},
    ],
    "constraints": [
        "One author only; there is no multi-user editing workflow.",
        "Comments are held until an administrator approves them.",
    ],
    "out_of_scope": [
        "Payment processing of any kind",
        "Newsletter delivery",
    ],
    "quality_attributes": [
        {"attribute": "accessibility",
         "target": "Every interactive control reachable and operable by keyboard."},
        {"attribute": "performance",
         "target": "A post page renders in under 300ms on a warm cache."},
    ],
}


_ARCHITECTURE = {
    "style": "layered monolith",
    "layers": [
        {"id": "presentation", "name": "Presentation",
         "responsibility": "HTTP routes, request parsing and response shaping.",
         "depends_on": ["application"]},
        {"id": "application", "name": "Application",
         "responsibility": "Use-case orchestration, business rules and "
                           "transaction boundaries.",
         "depends_on": ["domain"]},
        {"id": "domain", "name": "Domain",
         "responsibility": "Entities, value objects and the rules that belong "
                           "to the data itself.",
         "depends_on": []},
        {"id": "infrastructure", "name": "Infrastructure",
         "responsibility": "Persistence, queries and anything that talks to "
                           "the database.",
         "depends_on": ["domain"]},
    ],
    "modules": [
        {"id": "m_content", "name": "Content",
         "responsibility": "Posts, categories and comments: authoring, "
                           "publication and moderation.",
         "layer_span": ["presentation", "application", "domain",
                        "infrastructure"],
         "depends_on": ["m_auth"]},
        {"id": "m_auth", "name": "Access",
         "responsibility": "Administrator accounts, sign-in and session "
                           "lifetime.",
         "layer_span": ["presentation", "application", "domain",
                        "infrastructure"],
         "depends_on": []},
    ],
}


_ENUMS = [
    {"id": "PostStatus", "name": "PostStatus",
     "purpose": "Where a post sits in its publication lifecycle.",
     "values": [
         {"name": "draft", "description": "Written but never made public."},
         {"name": "published", "description": "Visible to every visitor."},
         {"name": "archived", "description": "Withdrawn from the index but "
                                             "still reachable by direct link."},
     ]},
]


# ──────────────────────────────── entities ────────────────────────────────


_CATEGORY = _c(
    "Category", "m_content", "domain", "entity",
    "A named grouping that posts are filed under, addressed by a unique slug.",
    attributes=[
        _a("id", "uuid", "Identifier of the category.", constraints=["primaryKey"]),
        _a("name", "string", "Display name shown in navigation and filters."),
        _a("slug", "string", "URL-safe unique key for the category.",
           constraints=["unique"]),
        _a("description", "string", "Optional blurb shown at the top of the "
                                    "category listing.", nullable=True),
        _a("created_at", "datetime", "When the category was created."),
        _a("updated_at", "datetime", "When the category was last changed."),
    ],
    relationships=[
        _r("association", "Post", "0..*",
           "A category groups any number of posts."),
    ],
    methods=[
        _m("rename", "Replace the display name of the category and stamp the "
                     "change time.",
           inputs=[_p("name", "string", "The new display name.")],
           post=["The name is the value supplied."],
           effects=["mutates the in-memory entity"]),
        _m("assign_slug", "Replace the slug of the category, which changes "
                          "every URL that points at it.",
           inputs=[_p("slug", "string", "The new URL-safe key.")],
           pre=["The slug is not already taken by another category."],
           raises=[("ConflictError", "another category already holds the slug")],
           effects=["mutates the in-memory entity"]),
    ],
)

_POST = _c(
    "Post", "m_content", "domain", "entity",
    "An article: its text, its publication state and the comments hanging off it.",
    attributes=[
        _a("id", "uuid", "Identifier of the post.", constraints=["primaryKey"]),
        _a("title", "string", "Headline shown in listings and on the page."),
        _a("slug", "string", "URL-safe unique key for the post.",
           constraints=["unique"]),
        _a("body", "text", "Full article text in Markdown."),
        _a("status", "PostStatus", "Where the post sits in its lifecycle.",
           default="draft"),
        _a("category_id", "uuid", "The category this post is filed under."),
        _a("author_id", "uuid", "The account that wrote the post."),
        _a("published_at", "datetime", "When the post went public, if it has.",
           nullable=True),
        _a("created_at", "datetime", "When the post was first saved."),
        _a("updated_at", "datetime", "When the post was last edited."),
    ],
    relationships=[
        _r("association", "Category", "1..1",
           "Every post is filed under exactly one category."),
        # One half of the deliberate model cycle.
        _r("composition", "Comment", "0..*",
           "A post owns its comments; deleting the post deletes them."),
    ],
    methods=[
        _m("publish", "Move the post to the published state and record the "
                      "moment it became public.",
           inputs=[_p("at", "datetime", "The instant to record as publication "
                                        "time.")],
           pre=["The post has a title and a body."],
           post=["The status is published and published_at is set."],
           raises=[("ValidationError", "the post has no body to publish")],
           effects=["mutates the in-memory entity"]),
        _m("unpublish", "Withdraw the post from public listings without "
                        "deleting it.",
           post=["The status is archived."],
           effects=["mutates the in-memory entity"]),
        _m("attach_comment", "Add a comment to the post's own collection.",
           inputs=[_p("comment", "Comment", "The comment to hang off this post.")],
           effects=["mutates the in-memory entity"]),
    ],
)

_COMMENT = _c(
    "Comment", "m_content", "domain", "entity",
    "A visitor's reply to a post, held unapproved until an administrator "
    "clears it.",
    attributes=[
        _a("id", "uuid", "Identifier of the comment.", constraints=["primaryKey"]),
        _a("post_id", "uuid", "The post this comment replies to."),
        _a("author_name", "string", "Display name the visitor typed."),
        _a("body", "text", "The comment text."),
        _a("approved", "bool", "Whether an administrator has cleared it.",
           default=False),
        _a("created_at", "datetime", "When the comment was submitted."),
    ],
    relationships=[
        # The other half of the deliberate model cycle.
        _r("association", "Post", "1..1",
           "Every comment belongs to exactly one post."),
    ],
    methods=[
        _m("approve", "Clear the comment so it appears under its post.",
           post=["The approved flag is true."],
           effects=["mutates the in-memory entity"]),
        _m("reject", "Refuse the comment and record why it was refused.",
           inputs=[_p("reason", "string", "Why the comment was refused.")],
           post=["The approved flag is false."],
           effects=["mutates the in-memory entity"]),
    ],
)

_ACCOUNT = _c(
    "Account", "m_auth", "domain", "entity",
    "An administrator's sign-in identity and password material.",
    attributes=[
        _a("id", "uuid", "Identifier of the account.", constraints=["primaryKey"]),
        _a("email", "string", "Sign-in address, unique across accounts.",
           constraints=["unique"]),
        _a("password_hash", "string", "Hashed password; the plain text is "
                                      "never stored."),
        _a("display_name", "string", "Name shown as the author of a post."),
        _a("created_at", "datetime", "When the account was created."),
    ],
    methods=[
        _m("verify_password", "Check a supplied password against the stored "
                              "hash in constant time.",
           inputs=[_p("password", "string", "The plain password to check.")],
           output=("bool", "True when the password matches the stored hash."),
           post=["No state changes either way."]),
        _m("change_password", "Replace the stored hash with one derived from a "
                              "new password.",
           inputs=[_p("password", "string", "The new plain password.")],
           pre=["The new password is at least twelve characters long."],
           raises=[("ValidationError", "the new password is too short")],
           effects=["mutates the in-memory entity"]),
    ],
)


# ────────────────────────────── repositories ──────────────────────────────
#
# Four children of one parent. This is the inheritance case the prompt design
# exists for, and the compiler has to name the parent in every child's reads.


_BASE_REPOSITORY = _c(
    "BaseRepository", "m_content", "infrastructure", "repository",
    "The persistence operations every repository shares: fetch by identifier, "
    "write, remove.",
    methods=[
        _m("get", "Fetch one record by its identifier, or nothing when there "
                  "is no such record.",
           inputs=[_p("record_id", "uuid", "Identifier of the record to fetch.")],
           output=("object", "The record, or null when the identifier matches "
                             "nothing."),
           effects=["SELECT by primary key"]),
        _m("save", "Write a record, inserting it when it is new and updating "
                   "it when it is not.",
           inputs=[_p("record", "object", "The record to write.")],
           output=("object", "The record as it stands after the write."),
           effects=["INSERT or UPDATE"]),
        _m("delete", "Remove one record by identifier.",
           inputs=[_p("record_id", "uuid", "Identifier of the record to remove.")],
           pre=["The record exists."],
           raises=[("NotFoundError", "no record carries that identifier")],
           effects=["DELETE by primary key"]),
    ],
)

_CATEGORY_REPOSITORY = _c(
    "CategoryRepository", "m_content", "infrastructure", "repository",
    "Every query the category aggregate needs, and nothing else.",
    extends="BaseRepository",
    methods=[
        _m("list_all", "Return every category ordered by display name.",
           output=("list<Category>", "All categories, alphabetical by name."),
           effects=["SELECT from categories"]),
        _m("by_slug", "Find the category holding a given slug.",
           inputs=[_p("slug", "string", "The slug to look up.")],
           output=("Category", "The matching category, or null when none "
                               "holds that slug."),
           effects=["SELECT from categories by slug"]),
        _m("save", "Write a category, inserting or updating as needed.",
           inputs=[_p("record", "Category", "The category to write.")],
           output=("Category", "The category as stored."),
           calls=["BaseRepository.save"],
           effects=["INSERT or UPDATE categories"]),
        _m("remove", "Delete a category once nothing references it.",
           inputs=[_p("record_id", "uuid", "Identifier of the category.")],
           pre=["No post is filed under the category."],
           raises=[("ConflictError", "posts still reference the category")],
           calls=["BaseRepository.delete"],
           effects=["DELETE from categories"]),
    ],
)

_POST_REPOSITORY = _c(
    "PostRepository", "m_content", "infrastructure", "repository",
    "Every query the post aggregate needs, including the paged public listing.",
    extends="BaseRepository",
    methods=[
        _m("list_published", "Return one page of published posts, newest first.",
           inputs=[_p("limit", "int", "How many posts to return."),
                   _p("offset", "int", "How many posts to skip.")],
           output=("list<Post>", "The requested page of published posts."),
           pre=["The limit is between one and one hundred."],
           effects=["SELECT from posts where status is published"]),
        _m("by_slug", "Find the post holding a given slug, whatever its status.",
           inputs=[_p("slug", "string", "The slug to look up.")],
           output=("Post", "The matching post, or null when none holds that "
                           "slug."),
           effects=["SELECT from posts by slug"]),
        _m("by_category", "Return every published post filed under one category.",
           inputs=[_p("category_id", "uuid", "Identifier of the category.")],
           output=("list<Post>", "Published posts in that category, newest "
                                 "first."),
           effects=["SELECT from posts by category_id"]),
        _m("save", "Write a post, inserting or updating as needed.",
           inputs=[_p("record", "Post", "The post to write.")],
           output=("Post", "The post as stored."),
           calls=["BaseRepository.save"],
           effects=["INSERT or UPDATE posts"]),
        _m("remove", "Delete a post and let the database cascade its comments.",
           inputs=[_p("record_id", "uuid", "Identifier of the post.")],
           calls=["BaseRepository.delete"],
           effects=["DELETE from posts"]),
    ],
)

_COMMENT_REPOSITORY = _c(
    "CommentRepository", "m_content", "infrastructure", "repository",
    "Every query the comment aggregate needs, always scoped to one post.",
    extends="BaseRepository",
    methods=[
        _m("list_for_post", "Return the comments on one post, oldest first.",
           inputs=[_p("post_id", "uuid", "Identifier of the post.")],
           output=("list<Comment>", "Comments on that post in submission "
                                    "order."),
           effects=["SELECT from comments by post_id"]),
        _m("count_for_post", "Count the approved comments on one post.",
           inputs=[_p("post_id", "uuid", "Identifier of the post.")],
           output=("int", "How many approved comments the post carries."),
           effects=["SELECT count from comments"]),
        _m("save", "Write a comment, inserting or updating as needed.",
           inputs=[_p("record", "Comment", "The comment to write.")],
           output=("Comment", "The comment as stored."),
           calls=["BaseRepository.save"],
           effects=["INSERT or UPDATE comments"]),
    ],
)

_ACCOUNT_REPOSITORY = _c(
    "AccountRepository", "m_auth", "infrastructure", "repository",
    "The account lookups sign-in needs.",
    extends="BaseRepository",
    methods=[
        _m("by_email", "Find the account registered under an email address.",
           inputs=[_p("email", "string", "The sign-in address to look up.")],
           output=("Account", "The matching account, or null when the address "
                              "is not registered."),
           effects=["SELECT from accounts by email"]),
        _m("save", "Write an account, inserting or updating as needed.",
           inputs=[_p("record", "Account", "The account to write.")],
           output=("Account", "The account as stored."),
           calls=["BaseRepository.save"],
           effects=["INSERT or UPDATE accounts"]),
    ],
)


# ──────────────────────────────── services ────────────────────────────────
#
# PostService and CommentService call each other. That is the second deliberate
# cycle, and it sits in a different section from the first one.


_SLUG_MAKER = _c(
    "SlugMaker", "m_content", "domain", "util",
    "Turns free text into URL-safe slugs and keeps them unique.",
    methods=[
        _m("slugify", "Reduce arbitrary text to a lowercase, hyphenated, "
                      "URL-safe string.",
           inputs=[_p("text", "string", "The text to reduce.")],
           output=("string", "The URL-safe form of the text."),
           static=True),
        _m("unique", "Append a numeric suffix until the slug is not already "
                     "taken.",
           inputs=[_p("base", "string", "The slug to make unique."),
                   _p("taken", "list<string>", "Slugs already in use.")],
           output=("string", "A slug that appears nowhere in the taken list."),
           static=True),
    ],
)

_CATEGORY_SERVICE = _c(
    "CategoryService", "m_content", "application", "service",
    "The rules around creating, renaming and retiring categories.",
    methods=[
        _m("list", "Return every category for navigation and for the admin "
                   "listing.",
           output=("list<Category>", "All categories, alphabetical by name."),
           calls=["CategoryRepository.list_all"]),
        _m("create", "Create a category, deriving a unique slug from its name.",
           inputs=[_p("name", "string", "Display name for the new category.")],
           output=("Category", "The category as stored."),
           pre=["The name is not blank."],
           raises=[("ValidationError", "the name is blank")],
           calls=["SlugMaker.slugify", "CategoryRepository.save"],
           effects=["INSERT into categories"]),
        _m("rename", "Change a category's display name, leaving its slug and "
                     "therefore its URLs alone.",
           inputs=[_p("category_id", "uuid", "Identifier of the category."),
                   _p("name", "string", "The new display name.")],
           output=("Category", "The category as stored after the rename."),
           raises=[("NotFoundError", "no category carries that identifier")],
           calls=["Category.rename", "CategoryRepository.save"],
           effects=["UPDATE categories"]),
        _m("remove", "Retire a category once no post is filed under it.",
           inputs=[_p("category_id", "uuid", "Identifier of the category.")],
           pre=["No post references the category."],
           raises=[("ConflictError", "posts are still filed under it")],
           calls=["CategoryRepository.remove"],
           effects=["DELETE from categories"]),
    ],
)

_POST_SERVICE = _c(
    "PostService", "m_content", "application", "service",
    "The rules around authoring, publishing and withdrawing posts.",
    methods=[
        _m("list_published", "Return one page of the public post index.",
           inputs=[_p("page", "int", "One-based page number."),
                   _p("size", "int", "How many posts each page holds.")],
           output=("list<Post>", "The requested page of published posts."),
           pre=["The page number is at least one."],
           calls=["PostRepository.list_published"]),
        _m("read", "Return one post by slug together with its approved "
                   "comments.",
           inputs=[_p("slug", "string", "The slug of the post to read.")],
           output=("Post", "The post, with its comments loaded."),
           raises=[("NotFoundError", "no post holds that slug")],
           # Cycle edge: PostService depends on CommentService.
           calls=["PostRepository.by_slug", "CommentService.list_for_post"]),
        _m("create", "Create a draft post with a unique slug derived from its "
                     "title.",
           inputs=[_p("title", "string", "Headline for the new post."),
                   _p("body", "text", "Article text in Markdown."),
                   _p("category_id", "uuid", "Category to file it under."),
                   _p("author_id", "uuid", "Account writing the post.")],
           output=("Post", "The draft post as stored."),
           pre=["The title is not blank.", "The category exists."],
           raises=[("ValidationError", "the title is blank"),
                   ("NotFoundError", "the category does not exist")],
           calls=["SlugMaker.slugify", "PostRepository.save"],
           effects=["INSERT into posts"]),
        _m("update", "Change the title or body of an existing post.",
           inputs=[_p("post_id", "uuid", "Identifier of the post."),
                   _p("title", "string", "Replacement headline."),
                   _p("body", "text", "Replacement article text.")],
           output=("Post", "The post as stored after the edit."),
           raises=[("NotFoundError", "no post carries that identifier")],
           calls=["PostRepository.save"],
           effects=["UPDATE posts"]),
        _m("publish", "Publish a post and stamp the moment it became public.",
           inputs=[_p("post_id", "uuid", "Identifier of the post."),
                   _p("at", "datetime", "Instant to record as publication "
                                        "time.")],
           output=("Post", "The published post as stored."),
           pre=["The post has a body."],
           post=["The post is visible in the public index."],
           raises=[("NotFoundError", "no post carries that identifier"),
                   ("ValidationError", "the post has no body")],
           calls=["Post.publish", "PostRepository.save"],
           effects=["UPDATE posts"]),
        _m("remove", "Delete a post along with every comment on it.",
           inputs=[_p("post_id", "uuid", "Identifier of the post.")],
           post=["Neither the post nor its comments remain."],
           # Cycle edge: PostService depends on CommentService again.
           calls=["CommentService.purge_for_post", "PostRepository.remove"],
           effects=["DELETE from posts", "DELETE from comments"]),
    ],
)

_COMMENT_SERVICE = _c(
    "CommentService", "m_content", "application", "service",
    "The rules around submitting comments and moderating them.",
    methods=[
        _m("list_for_post", "Return the approved comments on one post.",
           inputs=[_p("post_id", "uuid", "Identifier of the post.")],
           output=("list<Comment>", "Approved comments in submission order."),
           calls=["CommentRepository.list_for_post"]),
        _m("create", "Accept a comment on a published post and hold it for "
                     "moderation.",
           inputs=[_p("post_id", "uuid", "Identifier of the post."),
                   _p("author", "string", "Display name the visitor typed."),
                   _p("body", "text", "The comment text.")],
           output=("Comment", "The held comment as stored."),
           pre=["The post exists and is published."],
           post=["The comment is stored unapproved."],
           raises=[("NotFoundError", "the post does not exist"),
                   ("ValidationError", "the comment body is blank")],
           # Cycle edge: CommentService depends on PostService.
           calls=["PostService.read", "CommentRepository.save"],
           effects=["INSERT into comments"]),
        _m("approve", "Clear a held comment so it appears under its post.",
           inputs=[_p("comment_id", "uuid", "Identifier of the comment.")],
           output=("Comment", "The approved comment as stored."),
           raises=[("NotFoundError", "no comment carries that identifier")],
           calls=["Comment.approve", "CommentRepository.save"],
           effects=["UPDATE comments"]),
        _m("purge_for_post", "Delete every comment on one post and report how "
                             "many went.",
           inputs=[_p("post_id", "uuid", "Identifier of the post.")],
           output=("int", "How many comments were deleted."),
           calls=["CommentRepository.list_for_post"],
           effects=["DELETE from comments"]),
    ],
)

_ACCOUNT_SERVICE = _c(
    "AccountService", "m_auth", "application", "service",
    "Sign-in, session issue and session end for administrators.",
    methods=[
        _m("authenticate", "Check an email and password pair and return the "
                           "account when they match.",
           inputs=[_p("email", "string", "Sign-in address."),
                   _p("password", "string", "Plain password as typed.")],
           output=("Account", "The authenticated account."),
           raises=[("PermissionError", "the pair does not match any account")],
           calls=["AccountRepository.by_email", "Account.verify_password"]),
        _m("issue_session", "Mint a signed session token for an authenticated "
                            "account.",
           inputs=[_p("account", "Account", "The account to issue for.")],
           output=("string", "An opaque signed session token."),
           post=["The token is valid until it expires or is ended."]),
        _m("end_session", "Invalidate a session token so it can no longer be "
                          "used.",
           inputs=[_p("token", "string", "The session token to invalidate.")],
           post=["The token is refused by every later request."]),
    ],
)


# ────────────────────────────── dtos and controllers ──────────────────────────


_POST_SCHEMA = _c(
    "PostSchema", "m_content", "application", "dto",
    "Converts posts to JSON-safe dictionaries and validates incoming payloads.",
    methods=[
        _m("to_dict", "Render one post as a JSON-safe dictionary for the API.",
           inputs=[_p("post", "Post", "The post to render.")],
           output=("json", "The public representation of the post."),
           post=["No internal field appears in the output."]),
        _m("from_payload", "Validate an incoming post payload and return only "
                           "the fields the service accepts.",
           inputs=[_p("payload", "json", "The raw request body.")],
           output=("json", "The validated subset of the payload."),
           raises=[("ValidationError", "a required field is missing or badly "
                                       "typed")]),
    ],
)

_COMMENT_SCHEMA = _c(
    "CommentSchema", "m_content", "application", "dto",
    "Converts comments to JSON-safe dictionaries and validates incoming "
    "payloads.",
    methods=[
        _m("to_dict", "Render one comment as a JSON-safe dictionary for the "
                      "API.",
           inputs=[_p("comment", "Comment", "The comment to render.")],
           output=("json", "The public representation of the comment."),
           post=["The moderation flag never appears in the output."]),
        _m("from_payload", "Validate an incoming comment payload and return "
                           "only the fields the service accepts.",
           inputs=[_p("payload", "json", "The raw request body.")],
           output=("json", "The validated subset of the payload."),
           raises=[("ValidationError", "the author name or body is missing")]),
    ],
)

_POST_CONTROLLER = _c(
    "PostController", "m_content", "presentation", "controller",
    "The HTTP surface for posts: public reads and administrator writes.",
    methods=[
        _m("index", "Serve one page of the public post index.",
           inputs=[_p("page", "int", "One-based page number.",
                      required=False, default=1),
                   _p("size", "int", "Posts per page.",
                      required=False, default=10)],
           output=("json", "A page of rendered posts with paging metadata."),
           calls=["PostService.list_published", "PostSchema.to_dict"]),
        _m("show", "Serve one post by slug with its approved comments.",
           inputs=[_p("slug", "string", "Slug of the post to serve.")],
           output=("json", "The rendered post."),
           calls=["PostService.read", "PostSchema.to_dict"]),
        _m("create", "Accept a new draft post from an administrator.",
           inputs=[_p("payload", "json", "The request body describing the post.")],
           output=("json", "The rendered draft post."),
           calls=["PostSchema.from_payload", "PostService.create",
                  "PostSchema.to_dict"]),
        _m("update", "Accept an edit to an existing post.",
           inputs=[_p("post_id", "uuid", "Identifier of the post."),
                   _p("payload", "json", "The request body with the edits.")],
           output=("json", "The rendered post after the edit."),
           calls=["PostSchema.from_payload", "PostService.update",
                  "PostSchema.to_dict"]),
        _m("destroy", "Delete a post at an administrator's request.",
           inputs=[_p("post_id", "uuid", "Identifier of the post.")],
           calls=["PostService.remove"]),
    ],
)

_COMMENT_CONTROLLER = _c(
    "CommentController", "m_content", "presentation", "controller",
    "The HTTP surface for comments, always nested under one post.",
    methods=[
        _m("index", "Serve the approved comments on one post.",
           inputs=[_p("post_id", "uuid", "Identifier of the post.")],
           output=("json", "The rendered comments."),
           calls=["CommentService.list_for_post", "CommentSchema.to_dict"]),
        _m("create", "Accept a visitor's comment and hold it for moderation.",
           inputs=[_p("post_id", "uuid", "Identifier of the post."),
                   _p("payload", "json", "The request body with the comment.")],
           output=("json", "The rendered held comment."),
           calls=["CommentSchema.from_payload", "CommentService.create",
                  "CommentSchema.to_dict"]),
    ],
)

_CATEGORY_CONTROLLER = _c(
    "CategoryController", "m_content", "presentation", "controller",
    "The HTTP surface for categories: a public list and administrator writes.",
    methods=[
        _m("index", "Serve every category for navigation and filters.",
           output=("json", "The rendered categories."),
           calls=["CategoryService.list"]),
        _m("create", "Accept a new category from an administrator.",
           inputs=[_p("payload", "json", "The request body with the name.")],
           output=("json", "The rendered category."),
           calls=["CategoryService.create"]),
        _m("update", "Accept a rename of an existing category.",
           inputs=[_p("category_id", "uuid", "Identifier of the category."),
                   _p("payload", "json", "The request body with the new name.")],
           output=("json", "The rendered category after the rename."),
           calls=["CategoryService.rename"]),
        _m("destroy", "Retire a category at an administrator's request.",
           inputs=[_p("category_id", "uuid", "Identifier of the category.")],
           calls=["CategoryService.remove"]),
    ],
)

_AUTH_CONTROLLER = _c(
    "AuthController", "m_auth", "presentation", "controller",
    "The HTTP surface for administrator sign-in and sign-out.",
    methods=[
        _m("login", "Sign an administrator in and return a session token.",
           inputs=[_p("payload", "json", "The request body with email and "
                                         "password.")],
           output=("json", "The session token and the signed-in display name."),
           calls=["AccountService.authenticate", "AccountService.issue_session"]),
        _m("logout", "Sign the current administrator out.",
           calls=["AccountService.end_session"]),
    ],
)


_CLASSES = [
    _CATEGORY, _POST, _COMMENT, _ACCOUNT,
    _BASE_REPOSITORY, _CATEGORY_REPOSITORY, _POST_REPOSITORY,
    _COMMENT_REPOSITORY, _ACCOUNT_REPOSITORY,
    _SLUG_MAKER,
    _CATEGORY_SERVICE, _POST_SERVICE, _COMMENT_SERVICE, _ACCOUNT_SERVICE,
    _POST_SCHEMA, _COMMENT_SCHEMA,
    _POST_CONTROLLER, _COMMENT_CONTROLLER, _CATEGORY_CONTROLLER,
    _AUTH_CONTROLLER,
]


# ─────────────────────────────── data model ───────────────────────────────
#
# PostgreSQL types on purpose: the target profile has to remap every one of
# them, and each remap has to appear in program.overrides.


_TABLES = [
    {
        "name": "categories",
        "maps_to_class": "Category",
        "description": "Groupings that posts are filed under.",
        "columns": [
            _col("id", "UUID", "Identifier of the category.", pk=True),
            _col("name", "VARCHAR(120)", "Display name."),
            _col("slug", "VARCHAR(140)", "URL-safe unique key.", unique=True),
            _col("description", "TEXT", "Optional blurb.", nullable=True),
            _col("created_at", "TIMESTAMP", "When it was created."),
            _col("updated_at", "TIMESTAMP", "When it was last changed."),
        ],
        "foreign_keys": [],
        "indexes": [{"name": "idx_categories_slug", "columns": ["slug"],
                     "unique": True}],
        "validations": ["slug is lowercase and hyphenated"],
    },
    {
        "name": "accounts",
        "maps_to_class": "Account",
        "description": "Administrator sign-in identities.",
        "columns": [
            _col("id", "UUID", "Identifier of the account.", pk=True),
            _col("email", "VARCHAR(320)", "Sign-in address.", unique=True),
            _col("password_hash", "VARCHAR(255)", "Hashed password."),
            _col("display_name", "VARCHAR(120)", "Name shown as author."),
            _col("created_at", "TIMESTAMP", "When it was created."),
        ],
        "foreign_keys": [],
        "indexes": [{"name": "idx_accounts_email", "columns": ["email"],
                     "unique": True}],
        "validations": ["email matches RFC 5322"],
    },
    {
        "name": "posts",
        "maps_to_class": "Post",
        "description": "Articles and their publication state.",
        "columns": [
            _col("id", "UUID", "Identifier of the post.", pk=True),
            _col("title", "VARCHAR(200)", "Headline."),
            _col("slug", "VARCHAR(220)", "URL-safe unique key.", unique=True),
            _col("body", "TEXT", "Article text in Markdown."),
            _col("status", "VARCHAR(20)", "Lifecycle state.", default="draft"),
            _col("category_id", "UUID", "Category the post is filed under."),
            _col("author_id", "UUID", "Account that wrote the post."),
            _col("published_at", "TIMESTAMP", "When it went public.",
                 nullable=True),
            _col("created_at", "TIMESTAMP", "When it was first saved."),
            _col("updated_at", "TIMESTAMP", "When it was last edited."),
        ],
        "foreign_keys": [
            {"column": "category_id", "references": "categories.id",
             "on_delete": "RESTRICT"},
            {"column": "author_id", "references": "accounts.id",
             "on_delete": "RESTRICT"},
        ],
        "indexes": [
            {"name": "idx_posts_slug", "columns": ["slug"], "unique": True},
            {"name": "idx_posts_status_published_at",
             "columns": ["status", "published_at"], "unique": False},
        ],
        "validations": ["status is one of draft, published, archived",
                        "published_at is set whenever status is published"],
    },
    {
        "name": "comments",
        "maps_to_class": "Comment",
        "description": "Visitor replies, held until approved.",
        "columns": [
            _col("id", "UUID", "Identifier of the comment.", pk=True),
            _col("post_id", "UUID", "Post the comment replies to."),
            _col("author_name", "VARCHAR(120)", "Display name typed by the "
                                                "visitor."),
            _col("body", "TEXT", "The comment text."),
            _col("approved", "BOOLEAN", "Whether it has been cleared.",
                 default=False),
            _col("created_at", "TIMESTAMP", "When it was submitted."),
        ],
        "foreign_keys": [
            {"column": "post_id", "references": "posts.id",
             "on_delete": "CASCADE"},
        ],
        "indexes": [{"name": "idx_comments_post_id", "columns": ["post_id"],
                     "unique": False}],
        "validations": ["body is not blank"],
    },
]


# ──────────────────────────────── api ────────────────────────────────
#
# Post and Category carry every write verb. Comment and Account do not, and the
# admin coverage check is supposed to notice.


def _ep(endpoint_id: str, method: str, path: str, purpose: str, auth: str,
        handler: str, *, module: str, request=None, response=("void", ""),
        codes=()) -> dict:
    return {
        "id": endpoint_id,
        "module": module,
        "method": method,
        "path": path,
        "purpose": purpose,
        "auth": auth,
        "handler": handler,
        "request": {"fields": list(request or [])},
        "response": {"type": response[0], "description": response[1]},
        "status_codes": [{"code": c, "when": w} for c, w in codes],
    }


def _f(name: str, type_: str, description: str, required: bool = True) -> dict:
    return {"name": name, "type": type_, "required": required,
            "description": description}


_ENDPOINTS = [
    _ep("ep_post_list", "GET", "/api/posts",
        "Serve one page of the public post index.", "public",
        "PostController.index", module="m_content",
        request=[_f("page", "int", "One-based page number.", False),
                 _f("size", "int", "Posts per page.", False)],
        response=("list<Post>", "A page of published posts."),
        codes=[(200, "the page was served")]),
    _ep("ep_post_show", "GET", "/api/posts/<slug>",
        "Serve one post by slug together with its approved comments.", "public",
        "PostController.show", module="m_content",
        response=("Post", "The requested post."),
        codes=[(200, "the post was served"), (404, "no post holds that slug")]),
    _ep("ep_post_create", "POST", "/api/posts",
        "Create a draft post.", "admin",
        "PostController.create", module="m_content",
        request=[_f("title", "string", "Headline for the post."),
                 _f("body", "text", "Article text in Markdown."),
                 _f("category_id", "uuid", "Category to file it under.")],
        response=("Post", "The draft post that was created."),
        codes=[(201, "the draft was created"), (422, "validation failed"),
               (401, "no administrator session")]),
    _ep("ep_post_update", "PUT", "/api/posts/<post_id>",
        "Edit an existing post.", "admin",
        "PostController.update", module="m_content",
        request=[_f("title", "string", "Replacement headline."),
                 _f("body", "text", "Replacement article text.")],
        response=("Post", "The post after the edit."),
        codes=[(200, "the post was edited"), (404, "no such post"),
               (422, "validation failed")]),
    _ep("ep_post_delete", "DELETE", "/api/posts/<post_id>",
        "Delete a post and its comments.", "admin",
        "PostController.destroy", module="m_content",
        response=("void", ""),
        codes=[(204, "the post was deleted"), (404, "no such post")]),

    _ep("ep_category_list", "GET", "/api/categories",
        "Serve every category for navigation and filters.", "public",
        "CategoryController.index", module="m_content",
        response=("list<Category>", "All categories."),
        codes=[(200, "the categories were served")]),
    _ep("ep_category_create", "POST", "/api/categories",
        "Create a category.", "admin",
        "CategoryController.create", module="m_content",
        request=[_f("name", "string", "Display name for the category.")],
        response=("Category", "The category that was created."),
        codes=[(201, "the category was created"), (422, "the name was blank")]),
    _ep("ep_category_update", "PUT", "/api/categories/<category_id>",
        "Rename a category.", "admin",
        "CategoryController.update", module="m_content",
        request=[_f("name", "string", "The new display name.")],
        response=("Category", "The category after the rename."),
        codes=[(200, "the category was renamed"), (404, "no such category")]),
    _ep("ep_category_delete", "DELETE", "/api/categories/<category_id>",
        "Retire a category no post is filed under.", "admin",
        "CategoryController.destroy", module="m_content",
        response=("void", ""),
        codes=[(204, "the category was retired"),
               (409, "posts are still filed under it")]),

    _ep("ep_comment_list", "GET", "/api/posts/<post_id>/comments",
        "Serve the approved comments on one post.", "public",
        "CommentController.index", module="m_content",
        response=("list<Comment>", "Approved comments on that post."),
        codes=[(200, "the comments were served"), (404, "no such post")]),
    _ep("ep_comment_create", "POST", "/api/posts/<post_id>/comments",
        "Submit a comment for moderation.", "public",
        "CommentController.create", module="m_content",
        request=[_f("author", "string", "Display name to show."),
                 _f("body", "text", "The comment text.")],
        response=("Comment", "The held comment."),
        codes=[(201, "the comment was held"), (404, "no such post"),
               (422, "validation failed")]),

    _ep("ep_auth_login", "POST", "/api/auth/login",
        "Sign an administrator in.", "public",
        "AuthController.login", module="m_auth",
        request=[_f("email", "string", "Sign-in address."),
                 _f("password", "string", "Plain password.")],
        response=("json", "The session token and display name."),
        codes=[(200, "the sign-in succeeded"),
               (401, "the pair did not match")]),
    _ep("ep_auth_logout", "POST", "/api/auth/logout",
        "Sign the current administrator out.", "authenticated",
        "AuthController.logout", module="m_auth",
        response=("void", ""),
        codes=[(204, "the session was ended")]),
]


# ──────────────────────────────── ui ────────────────────────────────
#
# The call strings have to match endpoint method and path exactly, or the
# compiler cannot resolve which endpoints a screen needs.


_SCREENS = [
    {
        "id": "scr_home",
        "name": "Home",
        "route": "/",
        "actor": "visitor",
        "purpose": "The public index: a paged list of published posts with a "
                   "category filter.",
        "components": ["PostCard", "CategoryFilter", "Pagination"],
        "states": ["loading", "empty", "error", "loaded"],
        "calls": ["GET /api/posts", "GET /api/categories"],
    },
    {
        "id": "scr_post",
        "name": "Post",
        "route": "/posts/:slug",
        "actor": "visitor",
        "purpose": "One post in full, with its approved comments and a form "
                   "for adding another.",
        "components": ["PostBody", "CommentList", "CommentForm"],
        "states": ["loading", "not found", "error", "loaded", "submitting"],
        "calls": ["GET /api/posts/<slug>",
                  "GET /api/posts/<post_id>/comments",
                  "POST /api/posts/<post_id>/comments"],
    },
    {
        "id": "scr_admin_login",
        "name": "Admin sign-in",
        "route": "/admin/login",
        "actor": "admin",
        "purpose": "The sign-in form guarding every other admin screen.",
        # Deliberately a list of objects rather than of strings. Stage 8 asks
        # for strings and usually gets them, but not always, and the compiler
        # has to survive the other shape without inventing a filename out of
        # the whole record.
        "components": [{"name": "LoginForm",
                        "role": "Email and password fields with inline error "
                                "reporting."}],
        "states": ["idle", "submitting", "error"],
        "calls": ["POST /api/auth/login"],
    },
    {
        "id": "scr_admin_posts",
        "name": "Admin posts",
        "route": "/admin/posts",
        "actor": "admin",
        "purpose": "The administrator's post list, with create, edit and "
                   "delete.",
        "components": ["PostTable", "PostForm"],
        "states": ["loading", "empty", "error", "loaded", "saving"],
        "calls": ["GET /api/posts", "POST /api/posts",
                  "PUT /api/posts/<post_id>", "DELETE /api/posts/<post_id>"],
    },
]


# ─────────────────────────────── use cases ───────────────────────────────


_USE_CASES = [
    {
        "id": "uc_publish_post",
        "capability": "cap_write",
        "name": "Publish a post",
        "actor": "admin",
        "trigger": "The administrator presses Publish on a draft in the admin "
                   "post list.",
        "preconditions": ["The administrator holds a valid session.",
                          "The draft has a title and a body."],
        "main_flow": [
            {"step": 1, "by": "admin",
             "action": "Selects a draft in the admin post list and presses "
                       "Publish.",
             "calls": []},
            {"step": 2, "by": "system",
             "action": "Validates the session and routes the request to the "
                       "post controller.",
             "calls": ["PostController.update"]},
            {"step": 3, "by": "system",
             "action": "Checks the draft has a body, sets its status and "
                       "stamps the publication time.",
             "calls": ["PostService.publish", "Post.publish"]},
            {"step": 4, "by": "system",
             "action": "Writes the post back to the database inside one "
                       "transaction.",
             "calls": ["PostRepository.save"]},
            {"step": 5, "by": "system",
             "action": "Returns the published post and refreshes the admin "
                       "list.",
             "calls": ["PostSchema.to_dict"]},
        ],
        "alternate_flows": [
            {"condition": "The draft has no body",
             "steps": ["The service refuses with a validation error.",
                       "The admin list shows the error against that row."]},
            {"condition": "The session has expired",
             "steps": ["The request is refused with 401.",
                       "The browser is sent to the sign-in screen."]},
        ],
        "postconditions": ["The post is visible in the public index.",
                           "The publication time is recorded."],
    },
]


# ──────────────────────────────── assembly ────────────────────────────────


def blueprint() -> dict:
    """A fresh copy of the reference ROM.

    Deep-copied every time. Tests mutate what they are handed - a broken
    variant, a stack override, a class removed - and a shared module-level dict
    would carry those edits into the next test as a phantom failure.
    """
    return copy.deepcopy({
        "schema_version": 1,
        "source": {
            "proposal_path": "reference_rom.py",
            "project_name": "Quill",
            "project_type": "blog",
            "proposal_score": 100,
            "built_at": "2026-01-01T00:00:00+00:00",
        },
        "progress": {
            "completed": ["context", "architecture", "inventory", "classes",
                          "methods", "enums", "tables", "ui", "api",
                          "use_cases"],
            "failed": {},
            "calls_used": 0,
            "updated_at": "2026-01-01T00:00:00+00:00",
        },
        "design_context": _CONTEXT,
        "architecture": _ARCHITECTURE,
        "enums": _ENUMS,
        "classes": _CLASSES,
        "data_model": {"tables": _TABLES},
        "ui": {"screens": _SCREENS},
        "api": {"endpoints": _ENDPOINTS},
        "use_cases": _USE_CASES,
        "validation": {"status": "not run", "checked_at": None, "issues": []},
    })


def write(path: str | None = None) -> str:
    """Write the reference ROM to disk and return where it went.

    Only for eyeballing it and for the `compiler_runner.py --blueprint` path.
    The tests use `blueprint()` directly and never touch the filesystem.
    """
    target = path or os.path.join(SCRIPT_DIR, "test_output", "reference_rom.json")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as handle:
        json.dump(blueprint(), handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    return target


if __name__ == "__main__":
    from . import blueprint_engine

    data = blueprint()
    report = blueprint_engine.validate(data)
    print(f"reference ROM: {len(data['classes'])} classes, "
          f"{len(data['data_model']['tables'])} tables, "
          f"{len(data['api']['endpoints'])} endpoints, "
          f"{len(data['ui']['screens'])} screens, "
          f"{len(data['use_cases'])} use cases")
    print(f"validation: {report['status']}  "
          f"{report['error_count']} errors, {report['warning_count']} warnings")
    for issue in report["issues"]:
        print(f"  [{issue['severity']}] {issue['unit']}: {issue['detail']}")
