from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
CI_WORKFLOW = REPOSITORY_ROOT / ".github/workflows/ci.yml"
RELEASE_WORKFLOW = REPOSITORY_ROOT / ".github/workflows/release.yml"


def test_ci_workflow_runs_fast_checks_without_docker_builds():
    workflow = CI_WORKFLOW.read_text(encoding="utf-8")
    assert "docker compose -f compose.yaml config -q" in workflow
    assert "python3 scripts/check_docs_architecture.py" in workflow
    assert "docker/setup-buildx-action" not in workflow
    assert "docker/build-push-action" not in workflow
    assert "scripts/ci-container-smoke.sh" not in workflow


def test_release_workflow_publishes_the_public_multiarch_tag_contract():
    workflow = RELEASE_WORKFLOW.read_text(encoding="utf-8")
    required_fragments = (
        'tags:\n      - "v*"',
        "workflow_dispatch:",
        "uses: ./.github/workflows/test-backend.yml",
        "uses: ./.github/workflows/test-frontend.yml",
        "Tag must be valid SemVer prefixed with v",
        "Verify tag matches package version",
        "must match v$package_version from pyproject.toml",
        "git merge-base --is-ancestor",
        "IMAGE_NAME: ghcr.io/${{ github.repository_owner }}/meetflow",
        "packages: write",
        "uses: docker/setup-qemu-action@v4",
        "bash scripts/ci-container-smoke.sh meetflow:release-smoke",
        "platforms: linux/amd64,linux/arm64",
        "provenance: mode=max",
        "sbom: true",
        "type=raw,value=latest,enable=${{ !contains(github.ref_name, '-') }}",
        "steps.build.outputs.digest",
        "gh release create",
        "--prerelease",
    )
    missing = [fragment for fragment in required_fragments if fragment not in workflow]
    assert not missing, f"release workflow is missing: {missing}"
    assert workflow.index("scripts/ci-container-smoke.sh") < workflow.index("push: true")


def test_release_notes_include_the_immutable_image_pull_command():
    workflow = RELEASE_WORKFLOW.read_text(encoding="utf-8")
    assert "docker pull ${IMAGE_NAME}@${{ steps.build.outputs.digest }}" in workflow
