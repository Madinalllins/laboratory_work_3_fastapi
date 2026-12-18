from itertools import count

from errors import TicketNotFoundError
from schemas import Ticket


class TicketRepository:
    """Хранилище заявок одного процесса."""

    def __init__(self) -> None:
        self._tickets: dict[int, Ticket] = {}
        self._ids = count(1)

    def next_id(self) -> int:
        # Удаление тикета не освобождает его номер.
        return next(self._ids)

    def add(self, ticket: Ticket) -> Ticket:
        self._tickets[ticket.id] = ticket
        return ticket

    def get(self, ticket_id: int) -> Ticket:
        try:
            return self._tickets[ticket_id]
        except KeyError:
            raise TicketNotFoundError(ticket_id) from None

    def list_all(self) -> list[Ticket]:
        return list(self._tickets.values())

    def update(self, ticket: Ticket) -> Ticket:
        self.get(ticket.id)
        self._tickets[ticket.id] = ticket
        return ticket

    def delete(self, ticket_id: int) -> None:
        if self._tickets.pop(ticket_id, None) is None:
            raise TicketNotFoundError(ticket_id)
