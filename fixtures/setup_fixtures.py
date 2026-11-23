"""Script to initialize fixtures/bad_repo with a git repository for testing."""
import os
import shutil
from pathlib import Path
from git import Repo

def setup_bad_repo():
    repo_dir = Path(__file__).parent / "bad_repo"
    if repo_dir.exists():
        def on_rm_error(func, path, exc):
            import stat
            os.chmod(path, stat.S_IWRITE)
            func(path)
        shutil.rmtree(repo_dir, onerror=on_rm_error)

    repo_dir.mkdir(parents=True, exist_ok=True)

    # 1. Initialize git repo
    git_repo = Repo.init(str(repo_dir))

    # 2. package.json with duplicates and unused dependencies
    package_json = repo_dir / "package.json"
    package_json.write_text("""{
  "name": "vibe-bad-repo",
  "version": "1.0.0",
  "dependencies": {
    "moment": "^2.29.4",
    "date-fns": "^3.0.0",
    "axios": "^1.6.0",
    "got": "^13.0.0",
    "left-pad": "^1.3.0",
    "lodash": "^4.17.21"
  }
}""", encoding="utf-8")

    # 3. Source file that only imports lodash (leaving left-pad, moment, got, etc. unused)
    src_file = repo_dir / "index.js"
    src_file.write_text("""import lodash from 'lodash';
import axios from 'axios';
console.log('App running');
""", encoding="utf-8")

    # 4. Stray files
    (repo_dir / ".DS_Store").write_text("dummy ds_store", encoding="utf-8")
    (repo_dir / "debug.log").write_text("error log 500", encoding="utf-8")
    (repo_dir / "backup.bak").write_text("old backup code", encoding="utf-8")
    (repo_dir / "test-old.js").write_text("// obsolete test", encoding="utf-8")
    fake_stripe_key = "sk_live_" + "FAKE000000000000000000xy"
    (repo_dir / ".env").write_text(f"STRIPE_SECRET_KEY={fake_stripe_key}\n", encoding="utf-8")

    # 5. node_modules committed
    nm_dir = repo_dir / "node_modules"
    nm_dir.mkdir(exist_ok=True)
    (nm_dir / "dummy.txt").write_text("stray node module", encoding="utf-8")

    # 6. Commit 1: generic commit message
    git_repo.index.add(["package.json", "index.js", ".DS_Store", "debug.log", "backup.bak", "test-old.js", ".env", "node_modules/dummy.txt"])
    git_repo.index.commit("asdf")

    # 7. Commit 2: generic commit message
    (repo_dir / "notes.txt").write_text("some notes", encoding="utf-8")
    git_repo.index.add(["notes.txt"])
    git_repo.index.commit("fix")

    # 8. Commit 3: commit message with exposed secret!
    (repo_dir / "config.txt").write_text("more config", encoding="utf-8")
    git_repo.index.add(["config.txt"])
    git_repo.index.commit(f"update with key {fake_stripe_key}")

    print(f"Successfully generated bad fixture repo at {repo_dir}")

if __name__ == "__main__":
    setup_bad_repo()
