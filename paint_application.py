import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from PIL import Image, ImageDraw, ImageTk


WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 760
CANVAS_WIDTH = 900
CANVAS_HEIGHT = 560

BACKGROUND = "#404E3B"
PANEL = "#CFE2CE"
PRIMARY = "#4C6A4B"
PRIMARY_DARK = "#4C46CC"
BORDER = "#E7EAF0"
TEXT = "#172033"
MUTED = "#7B8495"
FONT = ("Segoe UI", 11)
FONT_BOLD = ("Segoe UI", 11, "bold")

root = tk.Tk()
root.title("Canvas Studio")
root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
root.minsize(1180, WINDOW_HEIGHT)
root.configure(bg=BACKGROUND)

current_color = "black"
brush_size = 5
tool = "brush"
filled_shapes = tk.BooleanVar(value=False)

start_x = start_y = None
last_x = last_y = None
preview_shape = None
canvas_image = None
shapes = []
selected_shape = None
shape_drag_mode = None

undo_stack = []

image = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), "white")
draw = ImageDraw.Draw(image)


def save_undo_state():
    undo_stack.append((image.copy(), [shape.copy() for shape in shapes]))
    if len(undo_stack) > 30:
        undo_stack.pop(0)


def choose_color():
    global current_color, tool
    selected = colorchooser.askcolor(
        parent=root,
        title="Choose a drawing color",
        color=current_color,
    )
    if selected[1]:
        current_color = selected[1]
        tool = "brush"
        update_selected_tool()
        color_preview.config(bg=current_color)


def set_tool(selected_tool):
    global tool
    tool = selected_tool
    update_selected_tool()
    cursor = "fleur" if selected_tool == "select" else (
        "dotbox" if selected_tool in ("brush", "eraser") else "crosshair"
    )
    canvas.config(cursor=cursor)


def set_quick_color(color):
    global current_color, tool
    current_color = color
    tool = "brush"
    color_preview.config(bg=color)
    update_selected_tool()


def change_brush_size(value):
    global brush_size
    brush_size = int(float(value))
    size_value.config(text=f"{brush_size} px")


def start_drawing(event):
    global last_x, last_y, start_x, start_y, selected_shape, shape_drag_mode
    x, y = clamp_canvas_point(event)
    if tool == "select":
        selected_shape = find_shape_at(x, y)
        shape_drag_mode = None
        if selected_shape is not None:
            shape = shapes[selected_shape]
            if abs(x - shape["x2"]) <= 9 and abs(y - shape["y2"]) <= 9:
                shape_drag_mode = "resize"
            else:
                shape_drag_mode = "move"
            save_undo_state()
        refresh_canvas()
        last_x, last_y = x, y
        return

    last_x, last_y = x, y
    start_x, start_y = x, y
    save_undo_state()


def clamp_canvas_point(event):
    x = max(0, min(CANVAS_WIDTH - 1, event.x))
    y = max(0, min(CANVAS_HEIGHT - 1, event.y))
    return x, y


def find_shape_at(x, y):
    for index in range(len(shapes) - 1, -1, -1):
        shape = shapes[index]
        padding = max(8, shape["width"])
        if (shape["x1"] - padding <= x <= shape["x2"] + padding
                and shape["y1"] - padding <= y <= shape["y2"] + padding):
            return index
    return None


def draw_motion(event):
    global last_x, last_y
    event_x, event_y = clamp_canvas_point(event)
    if tool == "select":
        if selected_shape is None or shape_drag_mode is None:
            return
        shape = shapes[selected_shape]
        if shape_drag_mode == "move":
            dx, dy = event_x - last_x, event_y - last_y
            dx = max(-shape["x1"], min(CANVAS_WIDTH - 1 - shape["x2"], dx))
            dy = max(-shape["y1"], min(CANVAS_HEIGHT - 1 - shape["y2"], dy))
            shape["x1"] += dx
            shape["x2"] += dx
            shape["y1"] += dy
            shape["y2"] += dy
        else:
            shape["x2"] = max(shape["x1"] + 1, event_x)
            shape["y2"] = max(shape["y1"] + 1, event_y)
            shape["x2"] = min(CANVAS_WIDTH - 1, shape["x2"])
            shape["y2"] = min(CANVAS_HEIGHT - 1, shape["y2"])
        last_x, last_y = event_x, event_y
        refresh_canvas()
        return

    if tool in ("brush", "eraser"):
        color = "white" if tool == "eraser" else current_color
        canvas.create_line(
            last_x,
            last_y,
            event_x,
            event_y,
            fill=color,
            width=brush_size,
            capstyle=tk.ROUND,
            smooth=True,
        )
        draw.line(
            (last_x, last_y, event_x, event_y),
            fill=color,
            width=brush_size,
        )
        last_x, last_y = event_x, event_y
    else:
        preview_shape_drawing(event)


def triangle_points(x1, y1, x2, y2):
    top = ((x1 + x2) // 2, y1)
    return [top, (x2, y2), (x1, y2)]


def preview_shape_drawing(event):
    global preview_shape
    if preview_shape is not None:
        canvas.delete(preview_shape)

    end_x, end_y = clamp_canvas_point(event)
    shape_x1, shape_x2 = sorted((start_x, end_x))
    shape_y1, shape_y2 = sorted((start_y, end_y))

    if tool == "line":
        preview_shape = canvas.create_line(
            shape_x1, shape_y1, shape_x2, shape_y2,
            fill=current_color, width=brush_size,
        )
    elif tool == "rectangle":
        preview_shape = canvas.create_rectangle(
            shape_x1, shape_y1, shape_x2, shape_y2,
            outline=current_color,
            fill=current_color if filled_shapes.get() else "",
            width=brush_size,
        )
    elif tool == "oval":
        preview_shape = canvas.create_oval(
            shape_x1, shape_y1, shape_x2, shape_y2,
            outline=current_color,
            fill=current_color if filled_shapes.get() else "",
            width=brush_size,
        )
    elif tool == "triangle":
        preview_shape = canvas.create_polygon(
            triangle_points(shape_x1, shape_y1, shape_x2, shape_y2),
            outline=current_color,
            fill=current_color if filled_shapes.get() else "",
            width=brush_size,
        )


def finish_drawing(event):
    global preview_shape, shape_drag_mode, selected_shape
    end_x, end_y = clamp_canvas_point(event)

    if tool == "select":
        shape_drag_mode = None
        refresh_canvas()
        return

    if tool == "line":
        shape_type = "line"
    elif tool == "rectangle":
        shape_type = "rectangle"
    elif tool == "oval":
        shape_type = "oval"
    elif tool == "triangle":
        shape_type = "triangle"
    else:
        shape_type = None

    if shape_type:
        x1, x2 = sorted((start_x, end_x))
        y1, y2 = sorted((start_y, end_y))
        shapes.append({
            "type": shape_type,
            "x1": x1,
            "y1": y1,
            "x2": x2,
            "y2": y2,
            "color": current_color,
            "width": brush_size,
            "filled": filled_shapes.get(),
        })
        selected_shape = len(shapes) - 1
        preview_shape = None
        refresh_canvas()


def render_image():
    rendered = image.copy()
    shape_draw = ImageDraw.Draw(rendered)
    for shape in shapes:
        bounds = (shape["x1"], shape["y1"], shape["x2"], shape["y2"])
        fill = shape["color"] if shape["filled"] else None
        if shape["type"] == "line":
            shape_draw.line(bounds, fill=shape["color"], width=shape["width"])
        elif shape["type"] == "rectangle":
            shape_draw.rectangle(
                bounds, outline=shape["color"], fill=fill, width=shape["width"]
            )
        elif shape["type"] == "oval":
            shape_draw.ellipse(
                bounds, outline=shape["color"], fill=fill, width=shape["width"]
            )
        elif shape["type"] == "triangle":
            points = triangle_points(
                shape["x1"], shape["y1"], shape["x2"], shape["y2"]
            )
            shape_draw.polygon(points, outline=shape["color"], fill=fill)
            if not shape["filled"]:
                shape_draw.line(
                    points + [points[0]],
                    fill=shape["color"],
                    width=shape["width"],
                )
    return rendered


def refresh_canvas():
    global canvas_image
    canvas.delete("all")
    canvas_image = ImageTk.PhotoImage(render_image())
    canvas.create_image(0, 0, anchor="nw", image=canvas_image)
    if selected_shape is not None and selected_shape < len(shapes):
        shape = shapes[selected_shape]
        canvas.create_rectangle(
            shape["x1"], shape["y1"], shape["x2"], shape["y2"],
            outline=PRIMARY, dash=(4, 3), width=1,
        )
        canvas.create_rectangle(
            shape["x2"] - 5, shape["y2"] - 5,
            shape["x2"] + 5, shape["y2"] + 5,
            fill="white", outline=PRIMARY, width=2,
        )


def undo():
    global image, draw, preview_shape, shapes, selected_shape, shape_drag_mode
    if not undo_stack:
        messagebox.showinfo("Undo", "Nothing to undo.")
        return
    image, shapes = undo_stack.pop()
    draw = ImageDraw.Draw(image)
    preview_shape = None
    selected_shape = None
    shape_drag_mode = None
    refresh_canvas()


def clear_canvas():
    global image, draw, preview_shape, shapes, selected_shape, shape_drag_mode
    if not messagebox.askyesno(
        "Clear canvas",
        "Clear everything from the canvas?",
        icon="question",
    ):
        return
    save_undo_state()
    image = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), "white")
    draw = ImageDraw.Draw(image)
    shapes = []
    selected_shape = None
    shape_drag_mode = None
    preview_shape = None
    refresh_canvas()


def open_image():
    global image, draw, shapes, selected_shape, shape_drag_mode
    file_path = filedialog.askopenfilename(
        parent=root,
        title="Open image",
        filetypes=[
            ("Image files", "*.png *.jpg *.jpeg *.bmp"),
            ("All files", "*.*"),
        ],
    )
    if not file_path:
        return
    try:
        opened = Image.open(file_path).convert("RGB")
        opened = opened.resize(
            (CANVAS_WIDTH, CANVAS_HEIGHT),
            Image.Resampling.LANCZOS,
        )
        save_undo_state()
        image = opened
        draw = ImageDraw.Draw(image)
        shapes = []
        selected_shape = None
        shape_drag_mode = None
        refresh_canvas()
    except Exception as error:
        messagebox.showerror("Error", f"Could not open image:\n{error}")


def save_image():
    file_path = filedialog.asksaveasfilename(
        parent=root,
        title="Save drawing",
        defaultextension=".png",
        filetypes=[
            ("PNG Image", "*.png"),
            ("JPEG Image", "*.jpg"),
            ("Bitmap Image", "*.bmp"),
        ],
    )
    if not file_path:
        return
    try:
        render_image().save(file_path)
        messagebox.showinfo("Saved", "Your drawing has been saved.")
    except Exception as error:
        messagebox.showerror("Error", f"Could not save image:\n{error}")


def make_button(parent, text, command, width=None):
    button = tk.Button(
        parent,
        text=text,
        command=command,
        bg=PANEL,
        fg=TEXT,
        activebackground="#EFEEFF",
        activeforeground=PRIMARY_DARK,
        font=("Segoe UI Symbol", 13, "bold"),
        relief="flat",
        bd=0,
        padx=10,
        pady=7,
        cursor="hand2",
        highlightthickness=1,
        highlightbackground=BORDER,
        highlightcolor=PRIMARY,
    )
    if width:
        button.config(width=width)
    return button


tool_buttons = {}
tool_colors = {
    "select": "#6366F1",
    "brush": "#F97316",
    "eraser": "#EC4899",
    "line": "#06B6D4",
    "rectangle": "#22C55E",
    "oval": "#3B82F6",
    "triangle": "#A855F7",
}


def update_selected_tool():
    for name, button in tool_buttons.items():
        if name == tool:
            button.config(
                bg=PRIMARY,
                fg="white",
                activebackground=PRIMARY_DARK,
                activeforeground="white",
                highlightbackground=PRIMARY,
            )
        else:
            button.config(
                bg=PANEL,
                fg=tool_colors[name],
                activebackground="#F4F7FB",
                activeforeground=tool_colors[name],
                highlightbackground=BORDER,
            )


header = tk.Frame(root, bg=PANEL, height=64)
header.pack(fill="x")
header.pack_propagate(False)

title = tk.Label(
    header,
    text="Draw",
    bg=PANEL,
    fg=TEXT,
    font=("Ink Free", 25, "bold"),
)
title.pack(side="left", padx=18)

tk.Label(
    header,
    text="Create your imagination!",
    bg=PANEL,
    fg=PRIMARY,
    font=("Ink Free", 12, "bold"),
).pack(side="left", padx=(4, 18), pady=(8, 0))

canvas_status = tk.Label(
    header,
    text=f"{CANVAS_WIDTH} × {CANVAS_HEIGHT}",
    bg=PANEL,
    fg=MUTED,
    font=("Ink Free", 11),
)
canvas_status.pack(side="right", padx=18)

actions_toolbar = tk.Frame(root, bg=BACKGROUND)
actions_toolbar.pack(fill="x", padx=18, pady=(12, 8))

actions_box = tk.Frame(actions_toolbar, bg=PANEL, highlightthickness=1,
                       highlightbackground=BORDER)
actions_box.pack(side="right")

undo_button = make_button(actions_box, "↶  Undo", undo)
undo_button.config(fg="#0EA5E9", activeforeground="#0284C7")
undo_button.pack(side="left", padx=4, pady=6)

clear_button = make_button(actions_box, "×  Clear", clear_canvas)
clear_button.config(fg="#EF4444", activeforeground="#DC2626")
clear_button.pack(side="left", padx=4, pady=6)

open_button = make_button(actions_box, "▣  Open", open_image)
open_button.config(fg="#F59E0B", activeforeground="#D97706")
open_button.pack(side="left", padx=4, pady=6)

save_button = make_button(actions_box, "Save", save_image)
save_button.config(bg="#16A34A", fg="white",
                   activebackground="#15803D",
                   activeforeground="white",
                   highlightbackground="#16A34A")
save_button.pack(side="left", padx=4, pady=6)

workspace = tk.Frame(root, bg=BACKGROUND)
workspace.pack(fill="both", expand=True, padx=18, pady=(0, 18))

sidebar = tk.Frame(workspace, bg=BACKGROUND, width=204)
sidebar.pack(side="left", fill="y")
sidebar.pack_propagate(False)

tools_box = tk.Frame(sidebar, bg=PANEL, highlightthickness=1,
                     highlightbackground=BORDER)
tools_box.pack(fill="x", pady=(2, 10))

tk.Label(tools_box, text="DRAWING TOOLS", bg=PANEL, fg=TEXT,
         font=FONT_BOLD).pack(anchor="w", padx=12, pady=(10, 5))

tool_grid = tk.Frame(tools_box, bg=PANEL)
tool_grid.pack(fill="x", padx=4, pady=(0, 8))
tool_grid.grid_columnconfigure(0, weight=1, uniform="tools")
tool_grid.grid_columnconfigure(1, weight=1, uniform="tools")

tool_items = [
    ("select", "↖", "Select"),
    ("brush", "✎", "Brush"),
    ("eraser", "⌫", "Eraser"),
    ("line", "╱", "Line"),
    ("rectangle", "□", "Rectangle"),
    ("oval", "○", "Oval"),
    ("triangle", "△", "Triangle"),
]
for name, icon, label in tool_items:
    button = make_button(
        tool_grid,
        f"{icon} {label}",
        lambda selected=name: set_tool(selected),
    )
    button.config(font=("Segoe UI", 10, "bold"), anchor="w", padx=2, pady=3)
    button.config(fg=tool_colors[name])
    button.grid(row=len(tool_buttons) // 2, column=len(tool_buttons) % 2,
                sticky="ew", padx=2, pady=2)
    tool_buttons[name] = button

options_box = tk.Frame(sidebar, bg=PANEL, highlightthickness=1,
                       highlightbackground=BORDER)
options_box.pack(fill="x", pady=(0, 10))

tk.Label(options_box, text="BRUSH OPTIONS", bg=PANEL, fg=TEXT,
         font=FONT_BOLD).pack(anchor="w", padx=12, pady=(10, 0))

size_slider = tk.Scale(
    options_box,
    from_=1,
    to=100,
    orient="horizontal",
    command=change_brush_size,
    length=170,
    bg=PANEL,
    fg=TEXT,
    troughcolor="#DDD6FE",
    activebackground=PRIMARY,
    highlightthickness=0,
    showvalue=False,
)
size_slider.set(5)
size_slider.pack(fill="x", padx=8, pady=(0, 0))

size_value = tk.Label(
    options_box,
    text="5 px",
    width=7,
    bg=PANEL,
    fg=TEXT,
    font=FONT_BOLD,
)
size_value.pack(anchor="e", padx=10, pady=(0, 4))

filled_check = tk.Checkbutton(
    options_box,
    text="Filled",
    variable=filled_shapes,
    bg=PANEL,
    fg=TEXT,
    activebackground=PANEL,
    activeforeground=TEXT,
    selectcolor=PANEL,
    font=FONT_BOLD,
    highlightthickness=0,
)
filled_check.pack(anchor="w", padx=8, pady=(0, 6))

quick_box = tk.Frame(sidebar, bg=PANEL, highlightthickness=1,
                     highlightbackground=BORDER)
quick_box.pack(fill="x")

tk.Label(
    quick_box,
    text="COLORS",
    bg=PANEL,
    fg=TEXT,
    font=FONT_BOLD,
).pack(anchor="w", padx=12, pady=(10, 5))

color_grid = tk.Frame(quick_box, bg=PANEL)
color_grid.pack(padx=8)

quick_colors = [
    ("black", "#111827"),
    ("red", "#EF4444"),
    ("blue", "#3B82F6"),
    ("green", "#22C55E"),
    ("yellow", "#EAB308"),
    ("purple", "#A855F7"),
]
for index, (name, color) in enumerate(quick_colors):
    tk.Button(
        color_grid,
        text="",
        command=lambda selected=color: set_quick_color(selected),
        bg=color,
        activebackground=color,
        width=3,
        height=2,
        relief="flat",
        bd=0,
        cursor="hand2",
        highlightthickness=1,
        highlightbackground=BORDER,
    ).grid(row=index // 3, column=index % 3, padx=4, pady=2)

color_controls = tk.Frame(quick_box, bg=PANEL)
color_controls.pack(fill="x", padx=10, pady=(4, 8))

tk.Label(color_controls, text="Current", bg=PANEL, fg=TEXT,
         font=FONT).pack(side="left")

color_preview = tk.Label(
    color_controls,
    text=" ",
    width=3,
    bg="black",
    relief="flat",
    bd=0,
)
color_preview.pack(side="left", padx=(6, 8))

color_picker_button = make_button(color_controls, "Pick", choose_color)
color_picker_button.config(
    fg="#EC4899",
    activeforeground="#DB2777",
    highlightbackground="#FBCFE8",
)
color_picker_button.pack(side="right")

canvas_area = tk.Frame(workspace, bg=BACKGROUND)
canvas_area.pack(side="left", fill="both", expand=True, padx=(14, 0))

canvas_frame = tk.Frame(
    canvas_area,
    bg=PANEL,
    padx=10,
    pady=10,
    highlightthickness=1,
    highlightbackground=BORDER,
)
canvas_frame.pack(expand=True, padx=2, pady=2)

canvas = tk.Canvas(
    canvas_frame,
    width=CANVAS_WIDTH,
    height=CANVAS_HEIGHT,
    bg="white",
    cursor="cross",
    highlightthickness=0,
)
canvas.pack()

canvas.bind("<Button-1>", start_drawing)
canvas.bind("<B1-Motion>", draw_motion)
canvas.bind("<ButtonRelease-1>", finish_drawing)

refresh_canvas()
update_selected_tool()
root.mainloop()
