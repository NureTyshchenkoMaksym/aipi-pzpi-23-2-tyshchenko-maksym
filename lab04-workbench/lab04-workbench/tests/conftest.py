import pytest
from workbench.service import build_service

@pytest.fixture(scope="module")
def svc(tmp_path_factory):
    return build_service("demo",tmp_path_factory.mktemp("service"))
