import tkinter as tk
from parking_logic import (
    CITY, START, DESTINATION, SPOTS, OCCUPIED,
    generate_history, AvailabilityModel, recommend
)

CELL_SIZE = 86
PAD = 18

C = {
    "bg": "#06090f",
    "surface": "#0d1320",
    "card": "#111a2b",
    "border": "#1f2e47",
    "text": "#e2e8f0",
    "dim": "#64748b",
    "cyan": "#00e5ff",       # BFS / Tech accent
    "cyan_glow": "#083b4a",
    "amber": "#ffb300",      # A* driving route
    "amber_glow": "#4a3300",
    "green": "#00e676",      # Free / Best
    "green_dim": "#0a2e1f",
    "red": "#ff3d57",        # Occupied
    "red_dim": "#330e17",
    "blue": "#3b82f6",       # Entry
    "purple": "#a855f7",     # Destination
    "road": "#0f1726",
    "wall": "#080c14",
}

def run_gui():
    root = tk.Tk()
    root.title("SMART PARKING // AI TELEMETRY CONSOLE")
    root.configure(bg=C["bg"])
    root.resizable(False, False)

    history = generate_history(SPOTS)
    model = AvailabilityModel().fit(history)

    anim_jobs = []

    def clear_animations():
        for job in anim_jobs:
            root.after_cancel(job)
        anim_jobs.clear()

    # ===== Top Tech Bar =====
    topbar = tk.Frame(root, bg=C["surface"], padx=22, pady=12,
                      highlightthickness=1, highlightbackground=C["border"])
    topbar.pack(fill=tk.X)

    tk.Label(
        topbar, text="◆  SMART PARKING AI",
        fg=C["cyan"], bg=C["surface"], font=("Consolas", 14, "bold")
    ).pack(side=tk.LEFT)

    tk.Label(
        topbar, text="A* PATHFINDING  |  BFS WALK  |  LAPLACE PREDICTION",
        fg=C["dim"], bg=C["surface"], font=("Consolas", 9)
    ).pack(side=tk.LEFT, padx=18)

    status_lbl = tk.Label(
        topbar, text="● SYSTEM READY",
        fg=C["green"], bg=C["surface"], font=("Consolas", 9, "bold")
    )
    status_lbl.pack(side=tk.RIGHT)

    # ===== Workspace =====
    body = tk.Frame(root, bg=C["bg"], padx=18, pady=16)
    body.pack()

    rows, cols = len(CITY), len(CITY[0])
    cw = cols * CELL_SIZE + PAD * 2
    ch = rows * CELL_SIZE + PAD * 2

    map_wrap = tk.Frame(body, bg=C["surface"],
                        highlightthickness=1, highlightbackground=C["border"])
    map_wrap.grid(row=0, column=0, padx=(0, 16))

    canvas = tk.Canvas(map_wrap, width=cw, height=ch, bg=C["surface"], highlightthickness=0)
    canvas.pack()

    # ===== Right Telemetry Panel =====
    side = tk.Frame(body, bg=C["surface"], width=300, padx=16, pady=16,
                    highlightthickness=1, highlightbackground=C["border"])
    side.grid(row=0, column=1, sticky="ns")
    side.grid_propagate(False)

    # Time Slider
    hdr = tk.Frame(side, bg=C["surface"])
    hdr.pack(fill=tk.X)
    tk.Label(hdr, text="ARRIVAL TIME", fg=C["dim"], bg=C["surface"],
             font=("Consolas", 8, "bold")).pack(side=tk.LEFT)
    hour_badge = tk.Label(hdr, text="16:00", fg=C["cyan"], bg=C["surface"],
                          font=("Consolas", 11, "bold"))
    hour_badge.pack(side=tk.RIGHT)

    hour_var = tk.IntVar(value=16)

    def on_slide(val):
        h = int(val)
        hour_badge.config(text=f"{h:02d}:00")

    slider = tk.Scale(
        side, from_=0, to=23, orient=tk.HORIZONTAL, variable=hour_var,
        command=on_slide, showvalue=False, bg=C["surface"], fg=C["cyan"],
        troughcolor=C["card"], activebackground=C["cyan"],
        highlightthickness=0, sliderrelief=tk.FLAT
    )
    slider.pack(fill=tk.X, pady=(4, 10))

    run_btn = tk.Button(
        side, text="▶  COMPUTE OPTIMAL ROUTE", command=lambda: compute(animate=True),
        bg=C["cyan"], activebackground="#38bdf8",
        fg="#06090f", activeforeground="#06090f",
        font=("Consolas", 10, "bold"), relief=tk.FLAT, cursor="hand2", pady=8
    )
    run_btn.pack(fill=tk.X, pady=(0, 12))

    # Primary Metric Card
    hero = tk.Frame(side, bg=C["card"], padx=12, pady=10,
                    highlightthickness=1, highlightbackground=C["green"])
    hero.pack(fill=tk.X, pady=(0, 8))
    tk.Label(hero, text="OPTIMAL NODE", fg=C["green"], bg=C["card"],
             font=("Consolas", 8, "bold")).pack(anchor="w")
    lbl_best = tk.Label(hero, text="—", fg=C["text"], bg=C["card"],
                        font=("Consolas", 16, "bold"))
    lbl_best.pack(anchor="w")

    # Availability Progress Bar
    bar_bg = tk.Canvas(hero, height=8, bg=C["bg"], highlightthickness=0)
    bar_bg.pack(fill=tk.X, pady=(6, 2))
    lbl_prob = tk.Label(hero, text="AVAILABILITY: —", fg=C["dim"], bg=C["card"],
                        font=("Consolas", 8))
    lbl_prob.pack(anchor="w")

    # Mini Stats Grid
    grid_stats = tk.Frame(side, bg=C["surface"])
    grid_stats.pack(fill=tk.X, pady=4)
    grid_stats.columnconfigure(0, weight=1)
    grid_stats.columnconfigure(1, weight=1)

    def mini_box(r, c, title, color):
        f = tk.Frame(grid_stats, bg=C["card"], padx=8, pady=6,
                     highlightthickness=1, highlightbackground=C["border"])
        f.grid(row=r, column=c, sticky="ew", padx=(0 if c == 0 else 4, 4 if c == 0 else 0), pady=3)
        tk.Label(f, text=title, fg=C["dim"], bg=C["card"], font=("Consolas", 7, "bold")).pack(anchor="w")
        v = tk.Label(f, text="—", fg=color, bg=C["card"], font=("Consolas", 11, "bold"))
        v.pack(anchor="w")
        return v

    lbl_drive = mini_box(0, 0, "A* DRIVE", C["amber"])
    lbl_walk = mini_box(0, 1, "BFS WALK", C["cyan"])
    lbl_wait = mini_box(1, 0, "EXP. WAIT", C["text"])
    lbl_cost = mini_box(1, 1, "TOTAL COST", C["green"])

    # Ranking Table
    tk.Label(side, text="CANDIDATE RANKING", fg=C["dim"], bg=C["surface"],
             font=("Consolas", 8, "bold")).pack(anchor="w", pady=(10, 4))
    rank_frame = tk.Frame(side, bg=C["card"], padx=8, pady=6,
                          highlightthickness=1, highlightbackground=C["border"])
    rank_frame.pack(fill=tk.X)

    # Legend
    leg = tk.Frame(side, bg=C["surface"])
    leg.pack(fill=tk.X, pady=(10, 0))
    for col, txt in [(C["amber"], "A* Drive"), (C["cyan"], "BFS Walk"), (C["green"], "Best")]:
        tk.Label(leg, text=f"■ {txt}", fg=col, bg=C["surface"],
                 font=("Consolas", 8)).pack(side=tk.LEFT, padx=(0, 10))

    # ===== Map Helpers =====
    def center(r, c):
        return PAD + c * CELL_SIZE + CELL_SIZE / 2, PAD + r * CELL_SIZE + CELL_SIZE / 2

    def draw_grid(best_spot=None):
        canvas.delete("all")
        for r, row in enumerate(CITY):
            for c, cell in enumerate(row):
                x1 = PAD + c * CELL_SIZE + 4
                y1 = PAD + r * CELL_SIZE + 4
                x2 = x1 + CELL_SIZE - 8
                y2 = y1 + CELL_SIZE - 8

                if cell == 'P':
                    occ = OCCUPIED[(r, c)]
                    fill = C["red_dim"] if occ else C["green_dim"]
                    border = C["red"] if occ else (C["green"] if (r, c) == best_spot else "#1a5c3c")
                    tag = "OCC" if occ else "FREE"
                    tcol = C["red"] if occ else C["green"]
                elif cell == 'E':
                    fill, border, tag, tcol = "#0f2547", C["blue"], "START", C["blue"]
                elif cell == 'D':
                    fill, border, tag, tcol = "#281340", C["purple"], "DEST", C["purple"]
                elif cell == '#':
                    fill, border, tag, tcol = C["wall"], "#141d2e", "///", "#26344d"
                else:
                    fill, border, tag, tcol = C["road"], C["border"], "", C["dim"]

                bw = 3 if (r, c) == best_spot else 1
                canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline=border, width=bw)

                # Small coordinate label inside each cell
                canvas.create_text(x1 + 18, y1 + 10, text=f"{r},{c}", fill="#334155",
                                   font=("Consolas", 7))

                if tag:
                    canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2 + 4, text=tag,
                                       fill=tcol, font=("Consolas", 11, "bold"))

    def draw_segment(p1, p2, glow_color, core_color, width=4, dashed=False):
        x1, y1 = center(*p1)
        x2, y2 = center(*p2)
        canvas.create_line(x1, y1, x2, y2, fill=glow_color, width=width + 8,
                           capstyle=tk.ROUND)
        dash = (7, 5) if dashed else None
        canvas.create_line(x1, y1, x2, y2, fill=core_color, width=width,
                           capstyle=tk.ROUND, dash=dash)

    def update_bar(prob):
        bar_bg.delete("all")
        w = 240
        fill_w = int(w * max(0, min(1, prob)))
        color = C["green"] if prob >= 0.6 else (C["amber"] if prob >= 0.35 else C["red"])
        bar_bg.create_rectangle(0, 0, fill_w, 8, fill=color, outline="")

    def compute(animate=True):
        clear_animations()
        hour = hour_var.get()
        results = recommend(CITY, START, DESTINATION, SPOTS, OCCUPIED, model, hour)

        for w in rank_frame.winfo_children():
            w.destroy()

        if not results:
            draw_grid()
            status_lbl.config(text="● NO SPOT", fg=C["red"])
            lbl_best.config(text="NONE")
            return

        best = results[0]
        draw_grid(best['spot'])

        lbl_best.config(text=f"NODE {best['spot']}")
        lbl_prob.config(text=f"AVAILABILITY: {best['probability']:.1%} @ {hour:02d}:00")
        update_bar(best['probability'])
        lbl_drive.config(text=f"{best['driving']} m")
        lbl_walk.config(text=f"{best['walking']} m")
        lbl_wait.config(text=f"{best['waiting']:.2f} min")
        lbl_cost.config(text=f"{best['cost']:.2f} min")

        for idx, item in enumerate(results):
            fg = C["green"] if idx == 0 else C["dim"]
            prefix = "▸" if idx == 0 else " "
            line = f"{prefix} {item['spot']}  |  {item['probability']*100:4.0f}%  |  {item['cost']:.2f}m"
            tk.Label(rank_frame, text=line, fg=fg, bg=C["card"],
                     font=("Consolas", 8, "bold" if idx == 0 else "normal"),
                     anchor="w").pack(fill=tk.X, pady=1)

        d_path = best['driving_path']
        w_path = best['walking_path']

        if not animate:
            for i in range(len(d_path) - 1):
                draw_segment(d_path[i], d_path[i + 1], C["amber_glow"], C["amber"], width=4)
            for i in range(len(w_path) - 1):
                draw_segment(w_path[i], w_path[i + 1], C["cyan_glow"], C["cyan"], width=3, dashed=True)
            status_lbl.config(text="● ROUTE LOCKED", fg=C["green"])
            return

        status_lbl.config(text="● TRACING A* ...", fg=C["amber"])
        delay = 0
        step = 110

        for i in range(len(d_path) - 1):
            p1, p2 = d_path[i], d_path[i + 1]
            job = root.after(delay, lambda a=p1, b=p2: draw_segment(a, b, C["amber_glow"], C["amber"], width=4))
            anim_jobs.append(job)
            delay += step

        job_mid = root.after(delay, lambda: status_lbl.config(text="● TRACING BFS ...", fg=C["cyan"]))
        anim_jobs.append(job_mid)

        for i in range(len(w_path) - 1):
            p1, p2 = w_path[i], w_path[i + 1]
            job = root.after(delay, lambda a=p1, b=p2: draw_segment(a, b, C["cyan_glow"], C["cyan"], width=3, dashed=True))
            anim_jobs.append(job)
            delay += step

        job_done = root.after(delay, lambda: status_lbl.config(text="● ROUTE LOCKED", fg=C["green"]))
        anim_jobs.append(job_done)

    draw_grid()
    compute(animate=True)
    root.mainloop()