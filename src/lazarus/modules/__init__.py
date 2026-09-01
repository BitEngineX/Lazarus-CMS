"""
The CMS layer: everything between the chat box and the engine.

The engine under `lazarus.engine` knows how to write a proposal, a blueprint
and a program, but nothing about projects, threads or a web request. These
modules are what a CMS adds around it:

    projects    where one site lives on disk
    session     the conversation, as a state machine
    executor    running a compiled program, one instruction at a time
    jobs        a background thread and the progress a page can poll
    toolchain   venv, pip, npm, build, publish
    runtime     serve.py, the import smoke test, start/stop of the built site
    repair      turning a real failure back into a corrected file

Nothing is re-exported here. `session` imports `executor`, which imports the
engine, which is a chain worth several hundred milliseconds at import time --
paid on `import lazarus.modules.projects` if this file pulled it all in, and
paid by every test that only wanted a slug.
"""
