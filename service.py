from datetime import datetime, timezone

from errors import InvalidStatusTransitionError
from repository import TicketRepository
from schemas import (
    ALLOWED_TRANSITIONS, Priority, Ticket, TicketCreate, TicketPage,
    TicketStatus, TicketUpdate,
)
from settings import Settings

# Порядок задан в Priority. Алфавитная сортировка поставила бы high перед low.
RANK = {priority: index for index, priority in enumerate(Priority)}


class TicketService:
    def __init__(self, repository: TicketRepository, settings: Settings):
        self.repo = repository
        self.settings = settings

    def create_ticket(self, payload: TicketCreate) -> Ticket:
        ticket = Ticket(
            **payload.model_dump(),
            id=self.repo.next_id(),
            status=TicketStatus.open,
            created_at=datetime.now(timezone.utc),
        )
        return self.repo.add(ticket)

    def get_ticket(self, ticket_id: int) -> Ticket:
        return self.repo.get(ticket_id)

    def list_tickets(self, sort_by: str, order: str, page: int,
                     page_size: int | None) -> TicketPage:
        size = min(page_size or self.settings.default_page_size,
                   self.settings.max_page_size)
        tickets = self.repo.list_all()

        def sort_key(ticket: Ticket):
            value = RANK[ticket.priority] if sort_by == "priority" else ticket.created_at
            return value, ticket.id  # При равных значениях порядок остаётся стабильным.

        # Сначала сортируем весь список, затем выбираем границы страницы.
        tickets.sort(key=sort_key, reverse=order == "desc")
        start = (page - 1) * size
        return TicketPage(items=tickets[start:start + size], total=len(tickets),
                          page=page, page_size=size)

    def update_ticket(self, ticket_id: int, changes: TicketUpdate) -> Ticket:
        current = self.repo.get(ticket_id)
        # Пропущенные поля сохраняются. Явный null снимает исполнителя или описание.
        patch = changes.model_dump(exclude_unset=True)
        target = patch.get("status", current.status)
        if target != current.status and target not in ALLOWED_TRANSITIONS[current.status]:
            raise InvalidStatusTransitionError(current.status, target)

        # Записываем копию только после всех проверок. При 409 ничего не изменится.
        updated = Ticket.model_validate({**current.model_dump(), **patch})
        return self.repo.update(updated)

    def delete_ticket(self, ticket_id: int) -> None:
        self.repo.delete(ticket_id)
