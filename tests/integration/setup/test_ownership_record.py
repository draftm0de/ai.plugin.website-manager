"""A damaged or hostile ownership record is refused by every setup command, without writing and without leaving the site folder."""

import json
import subprocess
import sys
import unittest

import static_setup

from tests.support import setup_helpers as h
from tests.support import setup_paths as helpers

SCRIPT = helpers.SITE_SCRIPT


MANAGED = ".project/specs/website.managed.json"


def create(root, domain="b.example", **kw):
    return static_setup.execute(h.opts("create", domain, root, **kw), h.FakeRunner())


def adopt(root, domain="adopted.example", **kw):
    return static_setup.execute(h.opts("adopt", domain, root, **kw), h.FakeRunner())


def cli(root, *argv):
    result = subprocess.run(
        [sys.executable, "-B", str(SCRIPT), *argv, "--root", str(root)],
        capture_output=True,
        text=True,
    )
    return result.returncode, result.stdout, result.stderr


GOOD_HASH = "a" * 64


class OwnershipRecordTests(unittest.TestCase):
    def setUp(self):
        self.root = h.repo()
        h.make_static_site(self.root)
        self.assertEqual(adopt(self.root)["state"], "adopted")
        create(self.root, "c.example")
        self.record = h.record_of(self.root)
        self.file = self.root / MANAGED

    def corrupt(self, mutate):
        data = json.loads(json.dumps(self.record))
        mutate(data)
        self.file.write_text(json.dumps(data))
        return self.file.read_bytes()

    def assert_refused(self, raw, label, *needles):
        before = h.snapshot(self.root)
        commands = [
            ("create", "c.example", "--type", "astro-static"),
            ("adopt", "adopted.example"),
            ("plan", "create", "d.example", "--type", "astro-static"),
            ("plan", "adopt", "adopted.example"),
            ("verify", "c.example"),
        ]
        for command in commands:
            for as_json in (False, True):
                argv = list(command) + (["--json"] if as_json else [])
                code, out, err = cli(self.root, *argv)
                where = f"{label}: {' '.join(argv)}"
                self.assertEqual(code, 1, (where, out, err))
                self.assertNotIn("Traceback", out + err, where)
                if as_json:
                    data = json.loads(out)
                    self.assertEqual(
                        (data["state"], data["exit"], data["codes"], err),
                        ("invalid", 1, ["RECORD_UNREADABLE"], ""),
                        where,
                    )
                    message, detail = (
                        data["message"],
                        "\n".join(data["details"]),
                    )  # the technical line stays beside the message
                    for needle in needles:
                        self.assertIn(needle, detail, where)
                else:
                    message = err
                self.assertTrue(
                    message.startswith(
                        "The setup action could not be completed, because the file "
                    ),
                    (where, message),
                )
                self.assertIn("which records what setup wrote, is damaged", message, where)
        self.assertEqual(h.snapshot(self.root), before, label)
        self.assertEqual(self.file.read_bytes(), raw, label)

    def test_missing_type(self):
        self.assert_refused(
            self.corrupt(lambda d: d["sites"]["c.example"].pop("type")),
            "type",
            "sites['c.example'].type",
        )

    def test_missing_mode_and_template_version(self):
        self.assert_refused(
            self.corrupt(lambda d: d["sites"]["c.example"].pop("mode")), "mode", ".mode"
        )
        self.record = h.record_of(self.root)
        self.assert_refused(
            self.corrupt(lambda d: d["sites"]["c.example"].pop("template_version")),
            "tv",
            "template_version",
        )

    def test_wrong_field_types(self):
        for label, mutate, needle in [
            ("type int", lambda d: d["sites"]["c.example"].update(type=5), ".type"),
            (
                "files list",
                lambda d: d["sites"]["c.example"].update(files=[]),
                ".files must be an object",
            ),
            ("sites list", lambda d: d.update(sites=[]), "sites must be an object"),
            (
                "project_files str",
                lambda d: d.update(project_files="x"),
                "project_files must be an object",
            ),
            ("version str", lambda d: d.update(version="1"), "version must be 1"),
            ("version bool", lambda d: d.update(version=True), "version must be 1"),
            ("entry null", lambda d: d["sites"].update({"c.example": None}), "must be an object"),
            (
                "sha int",
                lambda d: d["project_files"][".project/specs/website.schema.json"].update(sha256=1),
                "sha256",
            ),
        ]:
            self.record = h.record_of(self.root)
            self.assert_refused(self.corrupt(mutate), label, needle)
            self.file.write_text(json.dumps(self.record))

    def test_root_not_an_object(self):
        self.file.write_text("[]")
        self.assert_refused(b"[]", "array", "must be a JSON object")

    def test_invalid_hashes(self):
        for label, bad in [
            ("short", "abc"),
            ("upper", "A" * 64),
            ("non-hex", "z" * 64),
            ("long", "a" * 65),
            ("empty", ""),
        ]:
            self.record = h.record_of(self.root)
            raw = self.corrupt(
                lambda d, b=bad: d["sites"]["c.example"]["files"].update({"package.json": b})
            )
            self.assert_refused(raw, label, "sha256")

    def test_absolute_and_parent_paths(self):
        for label, rel, needle in [
            ("absolute", "/etc/passwd", "relative"),
            ("dotdot", "../../x", "'..'"),
            ("inner dotdot", "src/../../x", "'..'"),
            ("backslash", "src\\x", "relative"),
            ("empty segment", "src//x", "empty segment"),
            ("empty", "", "non-empty"),
            ("drive", "C:/x", "relative"),
        ]:
            self.record = h.record_of(self.root)
            raw = self.corrupt(
                lambda d, r=rel: d["sites"]["c.example"]["files"].update({r: GOOD_HASH})
            )
            self.assert_refused(raw, label, needle)

    def test_bad_project_file_path_and_site_key(self):
        raw = self.corrupt(
            lambda d: d["project_files"].update(
                {"../escape": {"sha256": GOOD_HASH, "template_version": "static-1"}}
            )
        )
        self.assert_refused(raw, "project path", "'..'")
        self.record = h.record_of(self.root)
        raw = self.corrupt(lambda d: d["sites"].update({"../x": d["sites"]["c.example"]}))
        self.assert_refused(raw, "site key", "not a site ID")

    def test_adopted_site_must_not_own_files(self):
        raw = self.corrupt(
            lambda d: d["sites"]["adopted.example"]["files"].update({"package.json": GOOD_HASH})
        )
        self.assert_refused(raw, "adopted", "owns no files")

    def test_unusable_json_and_non_utf8(self):
        self.file.write_text("{broken")
        self.assert_refused(b"{broken", "json", "not valid JSON")
        self.file.write_bytes(b"\xff\xfe\x00")
        self.assert_refused(b"\xff\xfe\x00", "utf8", "not valid JSON")

    def test_the_valid_record_is_accepted_and_paths_never_leave_the_site(self):
        code, out, err = cli(
            self.root, "plan", "create", "c.example", "--type", "astro-static"
        )  # no npm involved
        self.assertEqual((code, "ownership record" in out), (0, False), out)
        # a hostile path is refused before it is joined to the site folder
        outside = self.root.parent / f"victim-{self.root.name}"
        outside.write_text("untouched\n")
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        raw = self.corrupt(
            lambda d: d["sites"]["c.example"]["files"].update({f"../../{outside.name}": GOOD_HASH})
        )
        self.assert_refused(raw, "escape", "'..'")
        self.assertEqual(outside.read_text(), "untouched\n")


if __name__ == "__main__":
    unittest.main()
