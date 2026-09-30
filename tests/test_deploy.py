"""Deployment config sanity: Vercel entrypoint + config, slim deps, k8s manifests."""

import importlib.util
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def test_vercel_config_routes_everything_to_the_function():
    cfg = json.loads((ROOT / "vercel.json").read_text())
    assert cfg["outputDirectory"] == "public"
    assert "api/index.py" in cfg["functions"]
    assert {"source": "/(.*)", "destination": "/api/index"} in cfg["rewrites"]


def test_vercel_entrypoint_exposes_the_asgi_app():
    spec = importlib.util.spec_from_file_location("vercel_entry", ROOT / "api" / "index.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    from app.main import app

    assert module.app is app


def test_serverless_requirements_stay_slim():
    slim = (ROOT / "requirements.txt").read_text().lower()
    for heavy in ("fastembed", "onnxruntime", "torch", "sentence-transformers"):
        assert heavy not in slim, f"{heavy} would bloat the serverless bundle"
    assert "fastembed" in (ROOT / "requirements-server.txt").read_text()


def test_no_pyproject_to_confuse_the_vercel_build():
    # Vercel may install from pyproject.toml when present; requirements.txt is the contract.
    assert not (ROOT / "pyproject.toml").exists()


def test_kubernetes_manifests_are_valid_yaml():
    kinds = []
    for path in sorted((ROOT / "deploy" / "k8s").glob("*.yaml")):
        kinds += [doc["kind"] for doc in yaml.safe_load_all(path.read_text()) if doc]
    assert {"Deployment", "Service", "ConfigMap", "HorizontalPodAutoscaler"} <= set(kinds)
