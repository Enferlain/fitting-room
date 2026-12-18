import pytest

from fitting_room.bench_env import benchmark_config, benchmark_envs, split_env, task_env
from fitting_room.store import StoreError

CONFIG = """
exclude = ["x/**"]

[benchmark]
kind = "python+rust"
commit = "1111111111111111111111111111111111111111"
python = "3.14.5t"
rust = "1.97.1"
rust_manifests = ["native/Cargo.toml"]

[benchmark.variants.dec2026]
commit = "2222222222222222222222222222222222222222"
rust = "1.99.0"
"""


@pytest.fixture
def configs(tmp_path):
    d = tmp_path / "repos"
    d.mkdir()
    (d / "demo.toml").write_text(CONFIG)
    return d


def test_split_env():
    assert split_env("demo") == ("demo", None)
    assert split_env("demo@dec2026") == ("demo", "dec2026")
    with pytest.raises(StoreError):
        split_env("demo@../x")


def test_canonical_config_drops_variants(configs):
    base = benchmark_config("demo", configs)
    assert base["commit"].startswith("1111") and "variants" not in base


def test_variant_overrides_base(configs):
    variant = benchmark_config("demo@dec2026", configs)
    assert variant["commit"].startswith("2222")
    assert variant["rust"] == "1.99.0"
    assert variant["python"] == "3.14.5t" and variant["rust_manifests"] == ["native/Cargo.toml"]


def test_unknown_variant_is_refused(configs):
    with pytest.raises(StoreError, match="no \\[benchmark.variants.jan"):
        benchmark_config("demo@jan", configs)


def test_benchmark_envs_lists_variants(configs):
    assert benchmark_envs("demo", configs) == ["demo", "demo@dec2026"]


def test_task_env(tmp_path):
    task = tmp_path / "t"
    task.mkdir()
    (task / "task.toml").write_text('[metadata]\nrepo = "demo"\n')
    assert task_env(task) == "demo"
    (task / "task.toml").write_text('[metadata]\nrepo = "demo"\nbenchmark_env = "dec2026"\n')
    assert task_env(task) == "demo@dec2026"
    (task / "task.toml").write_text('[metadata]\nrepo = "demo"\nbenchmark_env = 3\n')
    with pytest.raises(StoreError):
        task_env(task)
