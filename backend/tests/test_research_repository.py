from unittest.mock import Mock
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models import FindingSource
from app.repositories.research import ResearchRepository
from app.schemas.persistence import FindingCreate


def test_create_finding_inserts_evidence_locator_without_updating_link() -> None:
    workspace_id = uuid4()
    run_id = uuid4()
    source_id = uuid4()
    locator = "quote-sha256:" + "a" * 64
    session = Mock(spec=Session)
    session.scalar.return_value = object()
    session.scalars.return_value = iter([source_id])

    ResearchRepository().create_finding(
        session,
        workspace_id,
        run_id,
        FindingCreate(
            claim="A supported synthetic claim",
            category="test",
            verification_state="supported",
            sources=[source_id],
            source_locators={source_id: locator},
        ),
    )

    links = list(session.add_all.call_args.args[0])
    assert len(links) == 1
    assert isinstance(links[0], FindingSource)
    assert links[0].source_id == source_id
    assert links[0].locator == locator
    assert session.execute.call_count == 0
