"""The one place that starts a model. Managed by the plugin manager, identical in every plugin.

Imported by run_cases.py and by the runners of a plugin; it is not run by itself. It uses the person's own sign-in through
the normal host command, never reads or copies credentials, installs nothing, changes no setting and takes no free host
options.

    ask(cli, prompt, schema)    no tools: an empty temporary folder and no stored session
    with HostRun(cli, plugin)   with tools: plugin copy and fresh project and data folders; turn(text) continues the session

Commands of a run with tools cannot write to the temporary folders of the system; a Codex run gets one of its own.
Claude Code also cannot read them, the home folder or other volumes.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/_shared/scripts"))
import messages_base

SHARED = Path(__file__).resolve().parents[2] / "skills/_shared"

CLIS = ("claude", "codex")
CLAUDE_MINIMUM = (
    2,
    1,
    314,
)  # older versions silently ignore the settings that confine the file tools
CLAUDE_TOOLS = ("Skill", "Bash", "Read", "Write", "Edit")
CODEX_OFF = ("apps", "plugins", "hooks", "multi_agent", "browser_use", "computer_use")
KEPT_ENVIRONMENT = (
    "PATH",
    "HOME",
    "USER",
    "LOGNAME",
    "SHELL",
    "LANG",
    "LC_ALL",
    "LC_CTYPE",
    "TERM",
    "TMPDIR",
    "CLAUDE_CONFIG_DIR",
    "CODEX_HOME",
)  # nothing else reaches a run with tools, so no tokens of the shell
NOT_COPIED = (
    ".git",
    ".local",
    ".tmp",
    ".env",
    ".env.*",
    "node_modules",
    "__pycache__",
    ".venv",
    ".idea",
    ".DS_Store",
)


def failure(kind, code, **facts):
    """A failure with a message code that callers can still catch as `kind`. Nothing of the person was changed."""
    return type("Failure", (messages_base.Failure, kind), {})(code, changed="none", **facts)


def _check(cli):
    if cli not in CLIS:
        raise failure(ValueError, "TEST_CLI_UNSUPPORTED", cli=str(cli))


def _run(args, text, cwd, timeout, env=None):
    try:
        done = subprocess.run(
            args,
            input=text,
            cwd=cwd,
            env=env,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
        return {"code": done.returncode, "stdout": done.stdout, "stderr": done.stderr}
    except subprocess.TimeoutExpired as exc:
        partial = [
            value.decode(errors="replace") if isinstance(value, bytes) else value or ""
            for value in (exc.stdout, exc.stderr)
        ]
        return {"code": 124, "stdout": partial[0], "stderr": partial[1]}


def answer_command(cli, schema=None, schema_file=None, response=None):
    """The host command of a call without tools."""
    _check(cli)
    if cli == "claude":
        args = [
            "claude",
            "-p",
            "--safe-mode",
            "--restricted",
            "--tools",
            "",
            "--strict-mcp-config",
            "--no-session-persistence",
            "--disable-slash-commands",
            "--output-format",
            "json",
        ]
        return args + (["--json-schema", json.dumps(schema)] if schema else [])
    args = [
        "codex",
        "exec",
        "--ignore-user-config",
        "--ephemeral",
        "--skip-git-repo-check",
        "--sandbox",
        "read-only",
        "--json",
        "--output-last-message",
        str(response),
    ]
    args += ["--output-schema", str(schema_file)] if schema else []
    for feature in ("shell_tool", "unified_exec") + CODEX_OFF:
        args += ["--disable", feature]
    return args + ["-"]


def ask(cli, prompt, schema=None, timeout=240):
    """One answer without tools. Returns code (124 on timeout), stdout, stderr and response (the last message Codex wrote)."""
    _check(cli)
    with (
        tempfile.TemporaryDirectory(prefix="fictional-model-") as directory,
        tempfile.TemporaryDirectory(prefix="fictional-schema-") as aside,
    ):
        work = Path(directory).resolve()  # stays empty: the working folder of a call without tools
        schema_file, response = (
            Path(aside).resolve() / "schema.json",
            Path(aside).resolve() / "response.json",
        )
        if schema:
            schema_file.write_text(json.dumps(schema))
        result = _run(answer_command(cli, schema, schema_file, response), prompt, work, timeout)
        result["response"] = response.read_text() if response.is_file() else ""
        return result


def claude_settings(root):
    closed = [
        "~/",
        str(root.parent),
        "/private/tmp",
        "/Volumes",
    ]  # root.parent: the temporary folder of the system
    return {
        "sandbox": {
            "enabled": True,
            "failIfUnavailable": True,
            "allowUnsandboxedCommands": False,
            "filesystem": {"denyRead": closed, "allowRead": [str(root)]},
        },
        "permissions": {
            "blockReadsOutsideWorkingDirectories": True,
            "blockWritesOutsideWorkingDirectories": True,
        },
    }


def host_command(cli, root, session, started):
    """The host command of one turn with tools; the text of the turn goes to standard input."""
    _check(cli)
    if cli == "claude":
        return [
            "claude",
            "-p",
            "--plugin-dir",
            str(root / "plugin"),
            "--setting-sources",
            "project",
            "--strict-mcp-config",
            "--settings",
            json.dumps(claude_settings(root)),
            "--add-dir",
            str(root / "plugin"),
            str(root / "data"),
            "--permission-mode",
            "acceptEdits",
            "--tools",
            ",".join(CLAUDE_TOOLS),
            "--allowedTools",
            *CLAUDE_TOOLS,
            "--disallowedTools",
            "WebFetch",
            "WebSearch",
            "--output-format",
            "stream-json",
            "--verbose",
            "--resume" if started else "--session-id",
            session,
        ]
    options = [
        "--json",
        "--skip-git-repo-check",
        "--ignore-user-config",
        "--ignore-rules",
        "-c",
        'web_search="disabled"',
        "-c",
        'sandbox_mode="workspace-write"',
        "-c",
        "sandbox_workspace_write.exclude_slash_tmp=true",
        "-c",
        "sandbox_workspace_write.writable_roots=" + json.dumps([str(root / "data")]),
    ]
    for feature in CODEX_OFF:
        options += ["--disable", feature]
    if started:
        return ["codex", "exec", "resume", *options, session, "-"]
    return ["codex", "exec", *options, "-C", str(root / "project"), "-"]


def _claude_version():
    done = _run(["claude", "--version"], "", None, 60)
    found = re.match(r"(\d+)\.(\d+)\.(\d+)", done["stdout"].strip())
    return tuple(int(part) for part in found.groups()) if found else (0, 0, 0)


class HostRun:
    """A run with tools. `plugin` is the folder of the plugin (its package); it is copied, never used in place.
    `project` and `data` are fresh folders the runner may fill with fictional files; `data` is XDG_CONFIG_HOME of the run.
    `notices` says what this run cannot exclude and what the host keeps; a runner puts them into its report."""

    def __init__(self, cli, plugin, timeout=420):
        _check(cli)
        self.cli, self.source, self.timeout = cli, Path(plugin), timeout

    def __enter__(self):
        if self.cli == "claude" and _claude_version() < CLAUDE_MINIMUM:
            raise failure(
                RuntimeError, "TEST_HOST_TOO_OLD", version=".".join(map(str, CLAUDE_MINIMUM))
            )
        self._directory = tempfile.TemporaryDirectory(prefix="fictional-host-")
        try:
            self._prepare(Path(self._directory.name).resolve())
        except BaseException:
            self._directory.cleanup()
            raise
        return self

    def __exit__(self, *exc):
        self._directory.cleanup()

    def _prepare(self, root):
        self.root, self.plugin, self.project, self.data = (
            root,
            root / "plugin",
            root / "project",
            root / "data",
        )
        ignored = shutil.ignore_patterns(*NOT_COPIED)
        for folder, names, files in os.walk(self.source):
            skipped = ignored(folder, names + files)
            names[:] = [name for name in names if name not in skipped]
            if any(
                (Path(folder) / name).is_symlink()
                for name in names + [f for f in files if f not in skipped]
            ):
                raise failure(ValueError, "TEST_PLUGIN_LINK", path=folder)
        shutil.copytree(self.source, self.plugin, ignore=ignored)
        self.project.mkdir()
        self.data.mkdir()
        self.notices = ["The host keeps the session history of this run."]
        if self.cli == "codex":
            (root / "tmp").mkdir()
            shutil.copytree(self.plugin / "skills", self.project / ".agents/skills")
            self.notices += [
                "Reading is not restricted in a Codex run.",
                "Personal Codex instructions and skills may be loaded.",
            ]
        elif (self.plugin / "hooks").exists():
            self.notices.append("Hooks of the tested plugin run outside the sandbox.")
        for notice in self.notices:
            print("NOTICE: " + notice, file=sys.stderr)
        self.new_session()

    def new_session(self):
        """The next turn starts a new conversation in the same folders."""
        self.session, self.started = str(uuid.uuid4()) if self.cli == "claude" else None, False

    def turn(self, text):
        """One turn. Returns code (124 on timeout), stdout (the events of the host), stderr, session and notices."""
        env = {key: os.environ[key] for key in KEPT_ENVIRONMENT if key in os.environ}
        env["XDG_CONFIG_HOME"] = str(self.data)
        if (
            self.cli == "codex"
        ):  # the sandbox closes /tmp; Claude Code brings its own temporary folder
            env.update(TMPDIR=str(self.root / "tmp"), TMPPREFIX=str(self.root / "tmp/zsh"))
        result = _run(
            host_command(self.cli, self.root, self.session, self.started),
            text,
            self.project,
            self.timeout,
            env,
        )
        if self.cli == "codex" and not self.started:
            for line in result["stdout"].splitlines():
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if isinstance(event, dict) and event.get("type") == "thread.started":
                    self.session = event.get("thread_id")
        self.started = self.session is not None
        return dict(result, session=self.session, notices=list(self.notices))
