from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.agendas.lifecycle import actual_duration_seconds
from app.agendas.models import AgendaItem
from app.agendas.outcome_tags import parse_outcome_tags
from app.agendas.service import AgendaService
from app.auth.models import User
from app.collaboration.activity import ActivityRecorder
from app.domain.enums import AgendaStatus, AgendaType
from app.errors import AppError
from app.meetings.models import Meeting
from app.meetings.policies import LifecyclePolicy
from app.projects.access import WorkspaceAccess
from app.time_utils import utcnow


@dataclass(frozen=True)
class AgendaIngestionResult:
    meeting: Meeting
    item: AgendaItem
    decisions: int
    actions: int
    questions: int


class AgendaIngestionService:
    """Ingest structured Markdown meeting notes into an agenda item and sync derived outcomes."""

    def __init__(self, session: Session):
        self.session = session

    def ingest(
        self,
        meeting_id: str,
        actor: User,
        *,
        notes_markdown: str,
        agenda_title: str | None = None,
        agenda_item_id: str | int | None = None,
        auto_complete_agenda: bool = False,
    ) -> AgendaIngestionResult:
        meeting = WorkspaceAccess(self.session).require_meeting_contribute(
            meeting_id, actor
        )
        LifecyclePolicy.require_mutable_status(meeting.status)
        agenda_service = AgendaService(self.session)
        tags = parse_outcome_tags(notes_markdown)

        target_id = str(agenda_item_id).strip() if agenda_item_id is not None else ""
        if target_id:
            item = agenda_service.get(target_id)
            if item.meeting_id != meeting.id:
                raise AppError(404, "agenda_item_not_found", "议题不存在")
            if agenda_title and agenda_title.strip():
                item.title = agenda_title.strip()
            item.notes_markdown = notes_markdown
            item.updated_by = actor.id
            item.version += 1
            meeting.updated_by = actor.id
            meeting.version += 1
            agenda_service.reconcile_derived_outcomes(item, tags, actor)
        else:
            raw_title = (agenda_title or "").strip()
            title = raw_title or "AI 纪要导入"
            items = agenda_service.list(meeting.id)
            existing = next(
                (row for row in items if raw_title and row.title.strip() == raw_title),
                None,
            )
            if existing is not None:
                item = existing
                item.notes_markdown = notes_markdown
                item.updated_by = actor.id
                item.version += 1
                meeting.updated_by = actor.id
                meeting.version += 1
                agenda_service.reconcile_derived_outcomes(item, tags, actor)
            else:
                item = AgendaItem(
                    meeting_id=meeting.id,
                    title=title,
                    agenda_type=AgendaType.discussion,
                    estimated_minutes=15,
                    notes_markdown=notes_markdown,
                    status=AgendaStatus.planned,
                    position=len(items),
                    version=1,
                    created_by=actor.id,
                    updated_by=actor.id,
                )
                self.session.add(item)
                meeting.version += 1
                meeting.updated_by = actor.id
                self.session.flush()
                agenda_service.reconcile_derived_outcomes(item, tags, actor)

        if auto_complete_agenda and item.status in {
            AgendaStatus.planned,
            AgendaStatus.in_progress,
        }:
            now = utcnow()
            if item.started_at is None:
                item.started_at = now
            item.status = AgendaStatus.completed
            item.completed_at = now
            item.actual_duration_seconds = actual_duration_seconds(item, now)

        decisions_count = sum(1 for t in tags if t.kind == "decision")
        actions_count = sum(1 for t in tags if t.kind == "action")
        questions_count = sum(1 for t in tags if t.kind == "question")

        ActivityRecorder(self.session).record(
            project_id=meeting.project_id,
            meeting_id=meeting.id,
            actor_user_id=actor.id,
            event_type="meeting.notes_ingested",
            subject_type="agenda_item",
            subject_id=item.id,
            payload={
                "title": item.title,
                "decisions": decisions_count,
                "actions": actions_count,
                "questions": questions_count,
            },
        )
        self.session.commit()
        return AgendaIngestionResult(
            meeting=meeting,
            item=item,
            decisions=decisions_count,
            actions=actions_count,
            questions=questions_count,
        )
