from pathlib import Path
import tempfile
import unittest

from cad_git.config import ConfigError
from cad_git.focus import (
    FocusSelection,
    render_cad_library_v1,
    validate_cad_library_selection,
)


class FocusTests(unittest.TestCase):
    def test_render_complete_library_schema(self):
        selection = FocusSelection.create(
            modules=["ci", "verification", "ci"],
            library_tests=["ir/test_nodes.py"],
            models=["simple-box"],
            api_probes=["sketch-cut"],
        )

        result = render_cad_library_v1("issue/42", selection)

        self.assertEqual(
            result,
            """schema: 1
branch: issue/42
modules: ["ci", "verification"]
library: true
library_tests: ["ir/test_nodes.py"]
models: ["simple-box"]
api_probes: ["sketch-cut"]
tasks: [test]
""",
        )

    def test_empty_selection_is_rejected_by_validation(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ConfigError, "cannot be empty"):
                validate_cad_library_selection(
                    Path(temporary),
                    FocusSelection.create(),
                )

    def test_selected_owner_paths_must_exist(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            selection = FocusSelection.create(modules=["missing"])
            with self.assertRaisesRegex(ConfigError, "unknown module"):
                validate_cad_library_selection(repo, selection)


if __name__ == "__main__":
    unittest.main()
