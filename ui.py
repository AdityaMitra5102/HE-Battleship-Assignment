import random
from textual.app import App, ComposeResult
from textual.widgets import DataTable, Header
from rich.text import Text

# fixed mapping: int -> (label, style)
MAPPING = {
    0: ("🌊", "dim"),
    1: ("🚢", "red"),
    2: ("🏄", "yellow"),
}

def render(v: int) -> Text:
    label, style = MAPPING.get(v)
    return Text(label, style=style, justify="center")


class PickCell(App[tuple[int, int] | None]):
    BINDINGS = [("q", "quit", "Quit")]
    CSS = "DataTable { height: auto; }"

    def __init__(self, matrix, title):
        super().__init__()
        self.matrix = matrix
        self.title = title
        self.ready = False

    def compose(self) -> ComposeResult:
        yield Header()
        yield DataTable(cursor_type="cell")

    def on_mount(self) -> None:
        table = self.query_one(DataTable)
        table.add_columns(*[str(c) for c in range(10)])
        for r, row in enumerate(self.matrix):
            table.add_row(*[render(v) for v in row], label=str(r))
        self.call_after_refresh(setattr, self, "ready", True)

    def _pick(self, position: tuple[int, int]) -> None:
        row, col = position
        if self.matrix[row][col] != 0:
            self.bell()
            self.notify("Cell already guessed", severity="warning", timeout=1.5)
            return
        self.exit((row, col))

    def on_data_table_cell_highlighted(self, event: DataTable.CellHighlighted) -> None:
        if self.ready:
            self._pick((event.coordinate.row, event.coordinate.column))

    def on_data_table_cell_selected(self, event: DataTable.CellSelected) -> None:
        self._pick((event.coordinate.row, event.coordinate.column))

def get_input(matrix, title=None):
    return PickCell(matrix, title).run()