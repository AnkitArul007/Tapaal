"""Validate the release gate without contacting either registry."""

import pytest
from scripts.check_release import check_release

pytestmark = pytest.mark.unit


def test_matching_release() -> None:
    check_release("v0.10.2", "0.10.2", "0.10.2")


@pytest.mark.parametrize("tag", ["vnext", "v1.2", "v01.2.3", "v1.2.3-rc1", "1.2.3"])
def test_malformed_release(tag: str) -> None:
    with pytest.raises(ValueError, match="stable"):
        check_release(tag, tag.removeprefix("v"), tag.removeprefix("v"))


@pytest.mark.parametrize(("project", "runtime"), [("1.2.3", "1.2.4"), ("1.2.4", "1.2.4")])
def test_mismatched_release(project: str, runtime: str) -> None:
    with pytest.raises(ValueError, match="must match"):
        check_release("v1.2.3", project, runtime)
