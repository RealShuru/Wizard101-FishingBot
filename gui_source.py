import asyncio
import threading
import queue
import datetime
from time import time
from tkinter import StringVar, BooleanVar
import customtkinter as ctk

# ── Theme ─────────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BG       = "#0d1117"
PANEL    = "#161b22"
CARD     = "#1c2333"
BORDER   = "#30363d"
ACCENT   = "#58a6ff"
ACCENT2  = "#1f6feb"
GLOW     = "#79c0ff"
TEXT     = "#e6edf3"
TEXT_DIM = "#8b949e"
SUCCESS  = "#3fb950"
ERROR    = "#f85149"
WARN     = "#d29922"
PURPLE   = "#bc8cff"


class FishBotApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("🎣  Fish Bot  ·  Wizard101")
        self.geometry("860x620")
        self.resizable(False, False)
        self.configure(fg_color=BG)

        self._bot_running = False
        self._stop_event  = threading.Event()
        self._log_queue   = queue.Queue()
        self._stats       = {"caught": 0, "start": 0.0, "pool": 0}

        self._build_ui()
        self._poll_log()

    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── Header ────────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=0, height=56)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        ctk.CTkLabel(hdr, text="🎣  Fish Bot",
                     font=ctk.CTkFont("Segoe UI", 20, weight="bold"),
                     text_color=GLOW).pack(side="left", padx=20)

        ctk.CTkLabel(hdr, text="Wizard101 Auto Fisher",
                     font=ctk.CTkFont("Segoe UI", 11),
                     text_color=TEXT_DIM).pack(side="left", padx=0)

        self._badge = ctk.CTkLabel(hdr, text=" ● IDLE ",
                                   font=ctk.CTkFont("Segoe UI", 11, weight="bold"),
                                   text_color=TEXT_DIM, fg_color=CARD, corner_radius=6)
        self._badge.pack(side="right", padx=20)

        # ── Main body ─────────────────────────────────────────────────────────
        body = ctk.CTkFrame(self, fg_color=BG)
        body.pack(fill="both", expand=True, padx=14, pady=10)
        body.columnconfigure(0, weight=0, minsize=270)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        # Left panel
        left = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=12, border_width=1, border_color=BORDER)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self._build_left(left)

        # Right panel
        right = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=12, border_width=1, border_color=BORDER)
        right.grid(row=0, column=1, sticky="nsew")
        self._build_right(right)

        # ── Footer ────────────────────────────────────────────────────────────
        ftr = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=0, height=56)
        ftr.pack(fill="x", side="bottom")
        ftr.pack_propagate(False)

        self._clear_btn = ctk.CTkButton(
            ftr, text="Clear Log", width=100, height=34,
            fg_color=CARD, hover_color=BORDER, text_color=TEXT_DIM,
            corner_radius=8, command=self._clear_log)
        self._clear_btn.pack(side="left", padx=14, pady=11)

        self._start_btn = ctk.CTkButton(
            ftr, text="▶   Start Bot", width=160, height=34,
            fg_color=ACCENT2, hover_color=ACCENT, text_color="#ffffff",
            font=ctk.CTkFont("Segoe UI", 13, weight="bold"),
            corner_radius=8, command=self._toggle)
        self._start_btn.pack(side="right", padx=14, pady=11)

    # ── Left panel ────────────────────────────────────────────────────────────
    def _build_left(self, parent):
        wrap = ctk.CTkScrollableFrame(parent, fg_color="transparent", scrollbar_button_color=BORDER)
        wrap.pack(fill="both", expand=True, padx=2, pady=2)

        # Filter section
        self._section(wrap, "FILTER")

        self._is_chest_var = StringVar(value="True")
        self._field(wrap, "Chest Only",
                    ctk.CTkOptionMenu(wrap, variable=self._is_chest_var,
                                      values=["True", "False"], width=220,
                                      fg_color=CARD, button_color=ACCENT2,
                                      button_hover_color=ACCENT,
                                      dropdown_fg_color=CARD, text_color=TEXT,
                                      font=ctk.CTkFont("Segoe UI", 12)))

        self._school_var = StringVar(value="Any")
        self._field(wrap, "School",
                    ctk.CTkOptionMenu(wrap, variable=self._school_var, width=220,
                                      values=["Any","Fire","Ice","Storm","Myth","Life","Death","Balance"],
                                      fg_color=CARD, button_color=ACCENT2,
                                      button_hover_color=ACCENT,
                                      dropdown_fg_color=CARD, text_color=TEXT,
                                      font=ctk.CTkFont("Segoe UI", 12)))

        self._rank_var = StringVar(value="0")
        self._field(wrap, "Rank  (0 = any)",
                    ctk.CTkEntry(wrap, textvariable=self._rank_var, width=220,
                                 fg_color=CARD, border_color=BORDER, text_color=TEXT,
                                 font=ctk.CTkFont("Segoe UI", 12)))

        self._id_var = StringVar(value="0")
        self._field(wrap, "Fish ID  (0 = any)",
                    ctk.CTkEntry(wrap, textvariable=self._id_var, width=220,
                                 fg_color=CARD, border_color=BORDER, text_color=TEXT,
                                 font=ctk.CTkFont("Segoe UI", 12)))

        # Size row
        ctk.CTkLabel(wrap, text="Size Range", font=ctk.CTkFont("Segoe UI", 11),
                     text_color=TEXT_DIM).pack(anchor="w", padx=14, pady=(8, 2))
        sr = ctk.CTkFrame(wrap, fg_color="transparent")
        sr.pack(fill="x", padx=14, pady=(0, 4))
        self._size_min_var = StringVar(value="0")
        self._size_max_var = StringVar(value="999")
        ctk.CTkEntry(sr, textvariable=self._size_min_var, width=95,
                     fg_color=CARD, border_color=BORDER, text_color=TEXT,
                     font=ctk.CTkFont("Segoe UI", 12), placeholder_text="Min").pack(side="left")
        ctk.CTkLabel(sr, text=" – ", text_color=TEXT_DIM,
                     font=ctk.CTkFont("Segoe UI", 13)).pack(side="left")
        ctk.CTkEntry(sr, textvariable=self._size_max_var, width=95,
                     fg_color=CARD, border_color=BORDER, text_color=TEXT,
                     font=ctk.CTkFont("Segoe UI", 12), placeholder_text="Max").pack(side="left")

        # Patches section
        self._section(wrap, "PATCHES")

        self._patch_vars = {}
        patches = [
            ("scare_fish",        "No Scare Fish"),
            ("bobber_rng",        "No Bobber RNG"),
            ("instant_notice",    "Instant Notice"),
            ("instant_fish",      "Instant Fish"),
            ("skip_bobbing",      "Skip Bobbing"),
            ("skip_catch_anim",   "Skip Catch Anim"),
            ("skip_struggle",     "Skip Struggle"),
            ("skip_summon_anim",  "Skip Summon Anim"),
            ("zero_cast_timer",   "Zero Cast Timer"),
            ("zero_summon_timer", "Zero Summon Timer"),
        ]
        for key, label in patches:
            var = BooleanVar(value=True)
            self._patch_vars[key] = var
            cb = ctk.CTkCheckBox(wrap, text=label, variable=var,
                                 text_color=TEXT, font=ctk.CTkFont("Segoe UI", 12),
                                 checkmark_color=BG, fg_color=ACCENT2,
                                 hover_color=ACCENT, border_color=BORDER,
                                 checkbox_width=18, checkbox_height=18)
            cb.pack(anchor="w", padx=16, pady=3)

    def _section(self, parent, title):
        f = ctk.CTkFrame(parent, fg_color="transparent", height=28)
        f.pack(fill="x", padx=12, pady=(14, 4))
        ctk.CTkLabel(f, text=title, font=ctk.CTkFont("Segoe UI", 10, weight="bold"),
                     text_color=ACCENT).pack(side="left")
        ctk.CTkFrame(f, fg_color=BORDER, height=1).pack(side="left", fill="x", expand=True, padx=(8, 0), pady=0)

    def _field(self, parent, label, widget):
        ctk.CTkLabel(parent, text=label, font=ctk.CTkFont("Segoe UI", 11),
                     text_color=TEXT_DIM).pack(anchor="w", padx=14, pady=(6, 2))
        widget.pack(fill="x", padx=14, pady=(0, 2))

    # ── Right panel ───────────────────────────────────────────────────────────
    def _build_right(self, parent):
        # Stats row
        stats_frame = ctk.CTkFrame(parent, fg_color="transparent", height=88)
        stats_frame.pack(fill="x", padx=12, pady=(12, 8))
        stats_frame.pack_propagate(False)

        self._s_caught = self._stat_card(stats_frame, "CAUGHT",    "0")
        self._s_pool   = self._stat_card(stats_frame, "IN POOL",   "—")
        self._s_time   = self._stat_card(stats_frame, "ELAPSED",   "0:00")
        self._s_rate   = self._stat_card(stats_frame, "SEC / FISH","—")

        # Divider
        ctk.CTkFrame(parent, fg_color=BORDER, height=1).pack(fill="x", padx=12, pady=(0, 8))

        # Log label
        ctk.CTkLabel(parent, text="LOG", font=ctk.CTkFont("Segoe UI", 10, weight="bold"),
                     text_color=ACCENT).pack(anchor="w", padx=14)

        # Log box
        self._log_box = ctk.CTkTextbox(
            parent, fg_color=CARD, text_color=TEXT,
            font=ctk.CTkFont("Consolas", 11),
            corner_radius=8, wrap="word", activate_scrollbars=True,
            border_width=1, border_color=BORDER)
        self._log_box.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        self._log_box.configure(state="disabled")

        tb = self._log_box._textbox
        tb.tag_config("info",    foreground=TEXT)
        tb.tag_config("success", foreground=SUCCESS)
        tb.tag_config("warn",    foreground=WARN)
        tb.tag_config("error",   foreground=ERROR)
        tb.tag_config("accent",  foreground=PURPLE)
        tb.tag_config("ts",      foreground=TEXT_DIM)

    def _stat_card(self, parent, label, initial):
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=10,
                            border_width=1, border_color=BORDER)
        card.pack(side="left", expand=True, fill="both", padx=4)
        ctk.CTkLabel(card, text=label, font=ctk.CTkFont("Segoe UI", 9, weight="bold"),
                     text_color=TEXT_DIM).pack(pady=(10, 0))
        val = ctk.CTkLabel(card, text=initial,
                           font=ctk.CTkFont("Segoe UI", 22, weight="bold"),
                           text_color=GLOW)
        val.pack(pady=(2, 10))
        return val

    # ── Logging ───────────────────────────────────────────────────────────────
    def _log(self, msg, level="info"):
        self._log_queue.put((msg, level))

    def _append_log(self, msg, level):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        tb = self._log_box._textbox
        tb.configure(state="normal")
        tb.insert("end", f"[{ts}] ", "ts")
        tb.insert("end", msg + "\n", level)
        tb.configure(state="disabled")
        tb.see("end")

    def _clear_log(self):
        tb = self._log_box._textbox
        tb.configure(state="normal")
        tb.delete("1.0", "end")
        tb.configure(state="disabled")

    def _poll_log(self):
        try:
            while True:
                msg, level = self._log_queue.get_nowait()
                self._append_log(msg, level)
        except queue.Empty:
            pass
        self._refresh_stats()
        self.after(200, self._poll_log)

    def _refresh_stats(self):
        c = self._stats["caught"]
        p = self._stats["pool"]
        s = self._stats["start"]
        self._s_caught.configure(text=str(c))
        self._s_pool.configure(text=str(p) if p else "—")
        if s:
            e = int(time() - s)
            self._s_time.configure(text=f"{e//60}:{e%60:02d}")
            if c:
                self._s_rate.configure(text=f"{round((time()-s)/c, 1)}s")

    # ── Bot control ───────────────────────────────────────────────────────────
    def _toggle(self):
        if self._bot_running:
            self._stop_event.set()
            self._bot_running = False
            self._start_btn.configure(text="▶   Start Bot", fg_color=ACCENT2, hover_color=ACCENT)
            self._badge.configure(text=" ● STOPPING ", fg_color=WARN, text_color=BG)
            self._log("Stop signal sent.", "warn")
        else:
            self._stop_event.clear()
            self._stats = {"caught": 0, "start": time(), "pool": 0}
            self._bot_running = True
            self._start_btn.configure(text="■   Stop Bot", fg_color="#b91c1c", hover_color=ERROR)
            self._badge.configure(text=" ● RUNNING ", fg_color=SUCCESS, text_color=BG)
            cfg = self._read_cfg()
            self._log(f"Starting — IS_CHEST={cfg['IS_CHEST']}  SCHOOL={cfg['SCHOOL']}", "accent")
            threading.Thread(target=self._run_thread, args=(cfg,), daemon=True).start()

    def _read_cfg(self):
        def _i(v, d):
            try: return int(v.get())
            except: return d
        return {
            "IS_CHEST": self._is_chest_var.get() == "True",
            "SCHOOL":   self._school_var.get(),
            "RANK":     _i(self._rank_var, 0),
            "ID":       _i(self._id_var, 0),
            "SIZE_MIN": _i(self._size_min_var, 0),
            "SIZE_MAX": _i(self._size_max_var, 999),
            "patches":  {k: v.get() for k, v in self._patch_vars.items()},
        }

    def _run_thread(self, cfg):
        try:
            asyncio.run(self._bot_main(cfg))
        except Exception as e:
            self._log(f"Fatal: {e}", "error")
        finally:
            self._bot_running = False
            self.after(0, lambda: (
                self._start_btn.configure(text="▶   Start Bot", fg_color=ACCENT2, hover_color=ACCENT),
                self._badge.configure(text=" ● IDLE ", fg_color=CARD, text_color=TEXT_DIM),
                self._log("Bot stopped.", "warn"),
            ))

    # ── Bot logic (unchanged) ─────────────────────────────────────────────────
    async def _bot_main(self, cfg):
        from wizwalker import ClientHandler, Keycode
        from wizwalker.memory import MemoryReader
        from wizwalker.memory.memory_objects.fish import FishStatusCode

        async def window_exists(client, window_name, *, check_if_visible=True):
            w = await client.root_window.get_windows_with_name(window_name)
            if check_if_visible:
                return len(w) > 0 and await w[0].is_visible()
            return len(w) > 0

        async def wait_for_window(client, window_name, *, timeout=10, check_if_visible=True):
            start = time()
            while not await window_exists(client, window_name, check_if_visible=check_if_visible):
                if time() - start >= timeout:
                    break

        async def wait_to_click(client, window_name, *, timeout=10):
            await wait_for_window(client, window_name, timeout=timeout)
            await asyncio.sleep(0.1)
            async with client.mouse_handler:
                await client.mouse_handler.click_window_with_name(window_name)

        async def sell_basket(client):
            await client.send_key(Keycode.V)
            while await window_exists(client, "Trash", check_if_visible=True):
                while not (await window_exists(client, "centerButton")):
                    try:
                        async with client.mouse_handler:
                            await client.mouse_handler.click_window_with_name("Trash")
                    except ValueError:
                        await asyncio.sleep(0.1)
                while await window_exists(client, "centerButton"):
                    try:
                        async with client.mouse_handler:
                            await client.mouse_handler.click_window_with_name("centerButton")
                    except ValueError:
                        await asyncio.sleep(0.1)
            await client.send_key(Keycode.V)

        async def fetch_fish_list(fishing_manager):
            while True:
                try:
                    return await fishing_manager.fish_list()
                except RuntimeError:
                    await asyncio.sleep(0.1)

        async def patch_memory(client):
            reader = MemoryReader(client._pymem)
            results = []

            async def nop(pattern, n, offset=0):
                addr = await reader.pattern_scan(pattern, return_multiple=False,
                                                 module="WizardGraphicalClient.exe") + offset
                old = await reader.read_bytes(addr, n)
                await reader.write_bytes(addr, b"\x90" * n)
                results.append((addr, old))

            async def write(pattern, data, offset=0):
                addr = await reader.pattern_scan(pattern, return_multiple=False,
                                                 module="WizardGraphicalClient.exe") + offset
                old = await reader.read_bytes(addr, len(data))
                await reader.write_bytes(addr, data)
                results.append((addr, old))

            p = cfg["patches"]
            tasks = []
            if p.get("scare_fish"):
                tasks.append(nop(rb"\xE8....\xEB.\x83\xF9\x04\x75.\xC7\x87", 5))
            if p.get("bobber_rng"):
                tasks.append(nop(rb"\x7D\x37\xC7\x83........\xC7\x83", 2))
            if p.get("instant_notice"):
                tasks.append(nop(rb"\x0F\x82....\xC7\x83........\x8B\x93", 6))
            if p.get("instant_fish"):
                tasks.append(nop(rb"\x74\x63\x48\x8B\xCF\xE8....\x0F", 2))
                tasks.append(nop(rb"\x0F\x82....\xF3\x44\x0F\x10\x0D....\x41\x0F\x2F\xC1", 6))
                tasks.append(nop(rb"\x0F\x86....\xF3\x41\x0F\x5C\xF2", 6))
                tasks.append(nop(rb"\x0F\x86....\x44\x0F\x2F\x05", 6))
                tasks.append(nop(rb"\x0F\x84....\x48\x8B\x8B....\x45\x32", 6))
                tasks.append(nop(rb"\x0F\x84....\xF3\x0F\x10\x70\x6C\x0F\x28\xC6", 6))
                tasks.append(nop(rb"\x0F\x86....\xF3\x0F\x10\x8B....\x0F\x28\xC1", 6))
                tasks.append(nop(rb"\x0F\x86....\xF3\x0F\x10\x83....\xF3\x0F\x5C\x83", 6))
                tasks.append(nop(rb"\x0F\x87....\xF2\x0F\x10\xB3....\xF2", 6))
            if p.get("skip_bobbing"):
                tasks.append(write(rb"\x0F\x82....\xF3\x0F\x11\x87", b"\xE9\x79\x05\x00\x00\x90"))
            if p.get("skip_catch_anim"):
                tasks.append(write(
                    rb"\x0F\x84....\x48..\x10\x02\x00\x00\xE8....\x84\xC0..\x48..\x78\x02\x00\x00\x00",
                    b"\xE9\x88\x00\x00\x00\x90"))
            if p.get("skip_struggle"):
                tasks.append(nop(rb"\x0F\x82....\x44..\xE4\x02\x00\x00\x48..\xC8\x02\x00\x00", 6))
            if p.get("skip_summon_anim"):
                tasks.append(nop(
                    rb"\x8B\x54\x24.\x48\x8B\xCF\xE8....\x90\x48\x8B\x5E.\x48\x85\xDB\x74\x2E\xBF....\x8B\xC7\xF0\x0F\xC1\x43.\x83\xF8.\x75\x1D\x48\x8B\x03\x48\x8B\xCB\xFF\x50.\xF0\x0F\xC1\x7B.\x83\xFF.\x75\x0A\x48\x8B\x03\x48\x8B\xCB\xFF\x50.\x90\x48\x8B\x5C\x24.\x48\x8B\x74\x24.\x48\x83\xC4.\x5F\xC3",
                    5, offset=7))
            if p.get("zero_cast_timer"):
                tasks.append(write(
                    rb"\x49\x8D.\xD0\x00\x00\x00\x48\x8B\x01\xBA\x14\x05\x00\x00\xFF\x50\x18",
                    b"\x00\x00\x00\x00", offset=11))
            if p.get("zero_summon_timer"):
                tasks.append(write(
                    rb"\x48\x8D.\xA0\x00\x00\x00\x48\x8B\x01\xBA\x14\x05\x00\x00\xFF\x50\x18",
                    b"\x00\x00\x00\x00", offset=11))
            await asyncio.gather(*tasks)
            return results

        async def reset_memory(client, patches):
            reader = MemoryReader(client._pymem)
            for addr, old in patches:
                await reader.write_bytes(addr, old)

        async def banish(fishing_manager):
            kept = []
            for fish in await fetch_fish_list(fishing_manager):
                tmpl = await fish.template()
                ok = True
                sz = await fish.size()
                if (await fish.is_chest()) != cfg["IS_CHEST"]:
                    ok = False
                if cfg["SCHOOL"] != "Any" and await tmpl.school_name() != cfg["SCHOOL"]:
                    ok = False
                if cfg["RANK"] != 0 and await tmpl.rank() != cfg["RANK"]:
                    ok = False
                if cfg["ID"] != 0 and await fish.template_id() != cfg["ID"]:
                    ok = False
                if sz < cfg["SIZE_MIN"] or sz > cfg["SIZE_MAX"]:
                    ok = False
                if not ok:
                    await fish.write_status_code(FishStatusCode.escaped)
                else:
                    kept.append(fish)
            return kept

        async def refresh_pond(client, fishing_manager):
            fish_list = await banish(fishing_manager)
            while len(fish_list) == 0:
                fish_windows = await client.root_window.get_windows_with_name("FishingWindow")
                while len(fish_windows) == 0:
                    async with client.mouse_handler:
                        await client.mouse_handler.click_window_with_name("OpenFishingButton")
                    fish_windows = await client.root_window.get_windows_with_name("FishingWindow")
                    await asyncio.sleep(0.2)
                fw = fish_windows[0]
                fsub = await fw.get_child_by_name("FishingSubWindow")
                bf = await fsub.get_child_by_name("BottomFrame")
                ic2 = await bf.get_child_by_name("Icon2")
                async with client.mouse_handler:
                    await client.mouse_handler.click_window(ic2)
                while True:
                    try:
                        if len(await fetch_fish_list(fishing_manager)) > 0:
                            break
                    except RuntimeError:
                        await asyncio.sleep(0.1)
                await asyncio.sleep(.5)
                fish_list = await banish(fishing_manager)

        handler = ClientHandler()
        client = handler.get_new_clients()[0]
        patches = []

        try:
            self._log("Connecting to Wizard101...", "accent")
            await client.activate_hooks()
            self._log("Applying memory patches...", "warn")
            patches = await patch_memory(client)
            self._log(f"{len(patches)} patches applied.", "success")
            fishing_manager = await client.game_client.fishing_manager()
            self._log("Ready — fishing loop started!", "success")

            fish_caught = 0
            while not self._stop_event.is_set():
                await refresh_pond(client, fishing_manager)
                fish_list = await fetch_fish_list(fishing_manager)
                self._stats["pool"] = len(fish_list)

                fish_windows = await client.root_window.get_windows_with_name("FishingWindow")
                while len(fish_windows) == 0:
                    async with client.mouse_handler:
                        await client.mouse_handler.click_window_with_name("OpenFishingButton")
                    fish_windows = await client.root_window.get_windows_with_name("FishingWindow")

                fw = fish_windows[0]
                fsub = await fw.get_child_by_name("FishingSubWindow")
                bf = await fsub.get_child_by_name("BottomFrame")
                ic1 = await bf.get_child_by_name("Icon1")
                async with client.mouse_handler:
                    await client.mouse_handler.click_window(ic1)

                is_hooked = False
                basket_full = False
                while not is_hooked and not self._stop_event.is_set():
                    if await window_exists(client, "MessageBoxModalWindow"):
                        await wait_to_click(client, "rightButton")
                        await sell_basket(client)
                        basket_full = False
                        break
                    fish_list = await fetch_fish_list(fishing_manager)
                    statuses = await asyncio.gather(*[f.status_code() for f in fish_list])
                    for s in statuses:
                        if s == FishStatusCode.unknown2:
                            is_hooked = True
                            break

                if basket_full or self._stop_event.is_set():
                    continue

                await client.send_key(Keycode.SPACEBAR)

                fish_failed = False
                t0 = time()
                while len(await client.root_window.get_windows_with_name("CaughtFishModalWindow")) == 0:
                    if time() - t0 >= 10:
                        fish_failed = True
                        break
                if fish_failed:
                    self._log("Timeout catching fish — retrying.", "warn")
                    continue

                while len(await client.root_window.get_windows_with_name("CaughtFishModalWindow")) > 0:
                    await client.send_key(Keycode.SPACEBAR)
                    await asyncio.sleep(0.1)

                fish_caught += 1
                self._stats["caught"] = fish_caught
                elapsed = round((time() - self._stats["start"]) / 60, 2)
                rate = round((elapsed / fish_caught) * 60, 2) if fish_caught else 0
                self._log(
                    f"Fish #{fish_caught}  |  Pool: {len(fish_list)-1}  |  {elapsed:.1f} min  |  {rate:.1f}s/fish",
                    "success")

                if fish_caught % 100 == 0 and not cfg["IS_CHEST"]:
                    self._log("Selling basket...", "warn")
                    await sell_basket(client)

        except Exception as e:
            self._log(f"Error: {e}", "error")
        finally:
            if patches:
                self._log("Reverting patches...", "warn")
                await reset_memory(client, patches)
            await handler.close()
            self._log("Handler closed.", "info")


if __name__ == "__main__":
    app = FishBotApp()
    app.mainloop()
