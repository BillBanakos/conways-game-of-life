# 1st-Year Hardcoded Project (Archive)

This folder preserves the **original 1st-year Electrical & Computer Engineering (University of Patras)** implementation of Conway's Game of Life **completely untouched** (`Conway's game of life.py`).

## How to Run
Requires only Python 3 with `tkinter` (bundled with standard Python installations):
```bash
python "Conway's game of life.py"
```

## Original Highlights
- Launch configuration dialog (`MainWindow`) with sliders for grid dimensions and cell size.
- Standard Conway's Game of Life (`B3/S23`) on a finite grid.
- **Custom Twist**: Built-in **Immortal Cells** (red, always alive) and **Dead Cells** (black, permanent barriers), plus random generation, manual cell selection, pause/continue, and speed control.

## Historical Technical Audit (What Was Fixed in `../extended/`)
Preserved here for learning and portfolio contrast—these issues are intentionally left unpatched in the 1st-year file and systematically resolved in the [Extended Edition](../extended/):

1. **Stacked `.after()` update loops**: Clicking `Random Generate`, `Initialize`, or `Start/Continue` schedules new recursive `.after()` callbacks without cancelling previous ones, causing runaway acceleration; `pause()` only halts one loop because `self.check` resets immediately.
2. **Nested `tk.Tk()` roots**: `ConwaysGameOfLife` instantiates a second `tk.Tk()` inside `MainWindow`'s root instead of `tk.Toplevel`.
3. **Recursive window recreation on `Clear`**: `clear()` destroys the window and instantiates a brand-new `ConwaysGameOfLife(...)` from inside the callback.
4. **Swapped dimensions & slider clamp mismatch**: `MainWindow.startProgram()` passes `Width` as `rows` and `Height` as `columns`, and sets initial values outside the `Scale` bounds.
5. **Full canvas recreation every tick**: `draw_grid()` deletes and rebuilds all $R \times C$ canvas rectangles on every frame.
6. **$O(N^2)$ button-grid selector**: `make_array_users()` creates $R \times C$ `tk.Button` widgets, scans all widgets per click, cannot deselect cells, and nests `self.buttons.append(row)` inside the column loop.
7. **Constraint layer edge cases**: Immortal and Dead cell matrices are independent and can collide silently, and Immortal cells are not initialized to alive on generation 0 before the first `update()`.
