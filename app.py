"""CET-6 六级词汇复习软件（Tkinter 单机版）。

启动: python app.py
数据: data/cet6_words.json（exam-data/CETVocabulary, CC BY-NC-SA 4.0）
进度: progress.json
"""

from __future__ import annotations

import json
import random
import tkinter as tk
import tkinter.font as tkfont
from datetime import date, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox

import audio
import srs
import store

BG = "#14161a"
CARD = "#1e2228"
CARD2 = "#2a3038"
CARD3 = "#333b45"
FG = "#eef1f5"
MUTED = "#98a2b3"
BORDER = "#333b45"
ACCENT = "#4f8cff"
ACCENT_DK = "#2f6fed"
GREEN = "#3fb950"
RED = "#f85149"
AMBER = "#e3b341"

GRADE_BY_KEY = {"1": "again", "2": "hard", "3": "good"}


def flat_button(parent, text, command=None, bg=CARD2, fg=FG, hover=None,
                font=None, padx=16, pady=8, anchor="center", justify="center",
                wraplength=0, **kwargs):
    btn = tk.Button(
        parent, text=text, command=command, bg=bg, fg=fg,
        activebackground=hover or ACCENT, activeforeground="#ffffff",
        relief="flat", bd=0, highlightthickness=0, cursor="hand2",
        font=font, padx=padx, pady=pady, anchor=anchor, justify=justify,
        wraplength=wraplength, **kwargs,
    )
    if hover:
        btn.bind("<Enter>", lambda _e: btn.configure(bg=hover))
        btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
    return btn


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.meta, self.words = store.load_dataset()
        self.prog = store.load_progress()
        self.definitions = sorted({w.get("definition", "") for w in self.words if w.get("definition")})
        self.quiz_pool = [w for w in self.words if w.get("definition")]

        self.queue: list[dict] = []
        self.current_word: dict | None = None
        self.revealed = False
        self.current_page = ""
        self.fav_items: list[dict] = []
        self.fav_current: dict | None = None
        self.quiz: dict | None = None
        self.quiz_stats = {"correct": 0, "wrong": 0, "total": 0}
        self.study_scope = self.prog["settings"].get("study_scope", "auto")
        if self.study_scope not in ("auto", "today", "yesterday", "learned", "all"):
            self.study_scope = "auto"
        self.quiz_scope = self.prog["settings"].get("quiz_scope", "all")
        if self.quiz_scope not in ("today", "all"):
            self.quiz_scope = "all"
        self.session_source = "auto"
        self.session_scope = "auto"
        self._wrap_width = 0
        self.accent = self.prog["settings"].get("accent", "us")
        if self.accent not in audio.ACCENTS:
            self.accent = "us"
        self.player = audio.AudioPlayer()

        self._setup_fonts()
        self._setup_window()
        self._build_header()
        self._build_pages()
        self._bind_keys()

        self.show_page("study")
        self._refresh_scope_buttons()
        self._refresh_quiz_scope_buttons()
        self.start_session("auto" if self.study_scope == "auto" else "scope")

    # ------------------------------------------------------------------ setup
    def _setup_fonts(self):
        families = set(tkfont.families(self.root))
        ui = next((f for f in ("Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", "SimHei") if f in families), "TkDefaultFont")
        serif = next((f for f in ("Georgia", "Cambria", "Times New Roman") if f in families), ui)
        self.f_ui = ui
        self.f_word = (serif, 40, "bold")
        self.f_word_mid = (serif, 30, "bold")
        self.f_ipa = (ui, 16)
        self.f_def = (ui, 21)
        self.f_sentence = (ui, 15)
        self.f_cn = (ui, 14)
        self.f_src = (ui, 9)
        self.f_body = (ui, 11)
        self.f_body_bold = (ui, 11, "bold")
        self.f_small = (ui, 10)
        self.f_hint = (ui, 13)
        self.f_title = (ui, 17, "bold")
        self.f_stat = (ui, 26, "bold")
        self.f_score = (ui, 12)
        self.f_sense = (ui, 12)
        self.f_sense_pos = (ui, 11, "bold")
        self.f_sense_head = (ui, 10, "bold")
        self.f_form = (ui, 11)
        self.f_form_label = (ui, 10)
        self.f_scope = (ui, 10, "bold")

    def _setup_window(self):
        self.root.title("CET-6 六级词汇复习")
        self.root.configure(bg=BG)
        self.root.minsize(860, 620)
        w, h = 1000, 700
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        x, y = max(0, (sw - w) // 2), max(0, (sh - h) // 2 - 20)
        self.root.geometry(f"{w}x{h}+{x}+{y}")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_header(self):
        header = tk.Frame(self.root, bg=BG, height=74)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        left = tk.Frame(header, bg=BG)
        left.pack(side="left", padx=24)
        tk.Label(left, text="CET-6 六级词汇", bg=BG, fg=FG, font=self.f_title).pack(anchor="w")
        tk.Label(left, text=f"官方大纲 · {len(self.words)} 词", bg=BG, fg=MUTED, font=self.f_small).pack(anchor="w")

        nav = tk.Frame(header, bg=BG)
        nav.pack(side="right", padx=20)
        self.nav: dict[str, tk.Button] = {}
        for key, label in (("study", "学习"), ("quiz", "测验"), ("favorites", "生词本"), ("stats", "统计")):
            btn = flat_button(nav, label, command=lambda k=key: self.show_page(k),
                              bg=BG, fg=MUTED, font=self.f_body_bold, padx=18, pady=7)
            btn.pack(side="left", padx=3)
            self.nav[key] = btn

        tk.Frame(self.root, bg=BORDER, height=1).pack(fill="x")

    def _build_pages(self):
        self.body = tk.Frame(self.root, bg=BG)
        self.body.pack(fill="both", expand=True)
        self.pages: dict[str, tk.Frame] = {
            "study": self._build_study_page(),
            "quiz": self._build_quiz_page(),
            "favorites": self._build_favorites_page(),
            "stats": self._build_stats_page(),
        }

    # ---------------------------------------------------------------- helpers
    def show_page(self, key: str):
        self.current_page = key
        for k, frame in self.pages.items():
            if k == key:
                frame.pack(fill="both", expand=True, padx=22, pady=14)
            else:
                frame.pack_forget()
        for k, btn in self.nav.items():
            btn.configure(bg=ACCENT if k == key else BG, fg="#ffffff" if k == key else MUTED)
        if key == "study":
            self._refresh_scope_buttons()
            self.refresh_study_status()
        elif key == "quiz":
            self._refresh_quiz_scope_buttons()
            if self.quiz is None:
                self.quiz_next()
        elif key == "favorites":
            self.refresh_favorites()
        elif key == "stats":
            self.refresh_stats()

    def _bind_keys(self):
        self.root.bind("<Key>", self.on_key)

    def on_key(self, event):
        if self.current_page == "study" and self.current_word:
            if event.keysym in ("Return", "KP_Enter"):
                self.next_card()
                return "break"
            if not self.revealed and event.keysym == "space":
                self.reveal_card()
                return "break"
            if self.revealed and event.char in GRADE_BY_KEY:
                self.grade_card(GRADE_BY_KEY[event.char])
                return "break"
        if self.current_page == "quiz" and self.quiz:
            if not self.quiz["answered"] and event.char in "1234":
                self.quiz_answer(int(event.char) - 1)
                return "break"
            if self.quiz["answered"] and event.keysym in ("Return", "KP_Enter"):
                self.quiz_next()
                return "break"
        return None

    # ------------------------------------------------------------------ study
    def _build_study_page(self):
        page = tk.Frame(self.body, bg=BG)
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(2, weight=1)

        status = tk.Frame(page, bg=BG)
        status.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.lbl_status = tk.Label(status, text="", bg=BG, fg=MUTED, font=self.f_small)
        self.lbl_status.pack(side="left")

        status_right = tk.Frame(status, bg=BG)
        status_right.pack(side="right")
        self.btn_replay = flat_button(status_right, "重播", command=self.replay_audio,
                                      bg=CARD2, fg=FG, hover=CARD3, font=self.f_small, padx=10, pady=3)
        self.btn_replay.pack(side="right")
        self.btn_accent = flat_button(
            status_right, f"发音：{'英音' if self.accent == 'uk' else '美音'}",
            command=self.toggle_accent, bg=CARD2, fg=FG, hover=CARD3,
            font=self.f_small, padx=10, pady=3)
        self.btn_accent.pack(side="right", padx=(6, 0))
        self.lbl_remain = tk.Label(status_right, text="", bg=BG, fg=MUTED, font=self.f_small)
        self.lbl_remain.pack(side="right", padx=(0, 10))

        scope_bar = tk.Frame(page, bg=BG)
        scope_bar.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        tk.Label(scope_bar, text="复习范围", bg=BG, fg=MUTED, font=self.f_small).pack(side="left", padx=(0, 8))
        self.scope_buttons: dict[str, tk.Button] = {}
        for scope_key, scope_label in (
            ("auto", "自动计划"), ("today", "当日"), ("yesterday", "昨日"), ("learned", "所学"), ("all", "全部"),
        ):
            btn = flat_button(scope_bar, scope_label,
                              command=lambda k=scope_key: self.change_study_scope(k),
                              bg=CARD2, fg=MUTED, hover=CARD3, font=self.f_scope, padx=12, pady=4)
            btn.pack(side="left", padx=(0, 4))
            self.scope_buttons[scope_key] = btn

        card = tk.Frame(page, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.grid(row=2, column=0, sticky="nsew")
        card.pack_propagate(False)
        self.study_card = card

        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill="both", expand=True, padx=46, pady=32)
        inner.bind("<Configure>", self._on_card_resize)
        inner.bind("<Button-1>", lambda _e: self.reveal_card())

        self.lbl_word = tk.Label(inner, text="", bg=CARD, fg=FG, font=self.f_word)
        self.lbl_word.pack(pady=(6, 4))
        self.lbl_word.bind("<Button-1>", lambda _e: self.reveal_card())

        self.lbl_ipa = tk.Label(inner, text="", bg=CARD, fg=MUTED, font=self.f_ipa)
        self.lbl_ipa.pack()
        self.lbl_ipa.bind("<Button-1>", lambda _e: self.reveal_card())

        self.lbl_hint = tk.Label(inner, text="", bg=CARD, fg=MUTED, font=self.f_hint)
        self.lbl_hint.pack(pady=34)
        self.lbl_hint.bind("<Button-1>", lambda _e: self.reveal_card())

        self.back_frame = tk.Frame(inner, bg=CARD)
        self.lbl_def = tk.Label(self.back_frame, text="", bg=CARD, fg=FG, font=self.f_def,
                                justify="left", anchor="w", wraplength=760)
        self.lbl_def.pack(anchor="w", fill="x")

        self.senses_wrap = tk.Frame(self.back_frame, bg=CARD)
        self.senses_text = tk.Text(
            self.senses_wrap, height=5, bg=CARD, fg=FG, font=self.f_sense,
            wrap="word", bd=0, highlightthickness=0, padx=0, pady=0,
            insertbackground=CARD, selectbackground=CARD3, takefocus=0,
        )
        self.senses_text.pack(side="left", fill="both", expand=True)
        senses_sb = tk.Scrollbar(self.senses_wrap, command=self.senses_text.yview, bg=CARD,
                                 troughcolor=CARD, activebackground=CARD3, bd=0,
                                 highlightthickness=0, width=10)
        senses_sb.pack(side="right", fill="y")
        self.senses_text.config(yscrollcommand=senses_sb.set)
        self._setup_senses_tags(self.senses_text)
        self.senses_text.bind("<MouseWheel>", lambda e: self._on_senses_wheel(e, self.senses_text))
        self.senses_wrap.pack(fill="x", pady=(10, 4))

        self.lbl_sentence = tk.Label(self.back_frame, text="", bg=CARD, fg="#c9d3e0", font=self.f_sentence,
                                     justify="left", anchor="w", wraplength=760)
        self.lbl_sentence.pack(anchor="w", fill="x", pady=(18, 2))
        self.lbl_cn = tk.Label(self.back_frame, text="", bg=CARD, fg=MUTED, font=self.f_cn,
                               justify="left", anchor="w", wraplength=760)
        self.lbl_cn.pack(anchor="w", fill="x")
        self.lbl_src = tk.Label(self.back_frame, text="", bg=CARD, fg="#6b7686", font=self.f_src,
                                justify="left", anchor="w", wraplength=760)
        self.lbl_src.pack(anchor="w", fill="x", pady=(10, 0))
        for w in (self.lbl_def, self.lbl_sentence, self.lbl_cn, self.lbl_src):
            w.bind("<Button-1>", lambda _e: self.reveal_card())

        actions = tk.Frame(page, bg=BG)
        actions.grid(row=3, column=0, sticky="ew", pady=(12, 2))
        actions.grid_columnconfigure(1, weight=1)
        self.study_actions = actions

        self.btn_reveal = flat_button(actions, "显示释义  (空格)", command=self.reveal_card,
                                      bg=ACCENT, fg="#ffffff", hover=ACCENT_DK, font=self.f_body_bold,
                                      padx=26, pady=11)
        self.btn_reveal.grid(row=0, column=0, sticky="w")

        self.grade_frame = tk.Frame(actions, bg=BG)
        self.grade_frame.grid(row=0, column=0, sticky="w")
        self.grade_frame.grid_remove()
        specs = (("不认识", "again", "#3a2226", "#ff9b9b", "#4a2a2f"),
                 ("模糊", "hard", "#3a3220", "#ffd479", "#4a4028"),
                 ("认识", "good", "#1f3326", "#9fe6b4", "#27402f"))
        for idx, (label, grade, bg, fg, hover) in enumerate(specs):
            b = flat_button(self.grade_frame, f"{idx + 1}  {label}",
                            command=lambda g=grade: self.grade_card(g),
                            bg=bg, fg=fg, hover=hover, font=self.f_body_bold, padx=22, pady=11)
            b.pack(side="left", padx=(0 if idx == 0 else 10, 0))

        self.btn_fav = flat_button(actions, "☆ 收藏", command=self.toggle_fav,
                                   bg=CARD2, fg=FG, hover=CARD3, font=self.f_body, padx=18, pady=10)
        self.btn_fav.grid(row=0, column=2, sticky="e")

        self.completion_frame = tk.Frame(actions, bg=BG)
        self.completion_frame.grid(row=0, column=0, columnspan=3, sticky="w")
        self.completion_frame.grid_remove()
        self.btn_more_new = flat_button(self.completion_frame, "再学 10 个新词",
                                        command=lambda: self.start_session("extra"),
                                        bg=ACCENT, fg="#ffffff", hover=ACCENT_DK, font=self.f_body_bold, padx=20, pady=10)
        self.btn_more_new.pack(side="left", padx=(0, 10))
        self.btn_restart = flat_button(self.completion_frame, "重新复习本范围",
                                       command=self.restart_session,
                                       bg=CARD2, fg=FG, hover=CARD3, font=self.f_body, padx=18, pady=10)
        self.btn_go_quiz = flat_button(self.completion_frame, "去测验", command=lambda: self.show_page("quiz"),
                                       bg=CARD2, fg=FG, hover=CARD3, font=self.f_body, padx=18, pady=10)
        self.btn_go_quiz.pack(side="left", padx=(0, 10))
        flat_button(self.completion_frame, "查看统计", command=lambda: self.show_page("stats"),
                    bg=CARD2, fg=FG, hover=CARD3, font=self.f_body, padx=18, pady=10).pack(side="left")

        return page

    def _on_card_resize(self, event):
        width = max(320, event.width - 12)
        if width == self._wrap_width:
            return
        self._wrap_width = width
        for lbl in (self.lbl_def, self.lbl_sentence, self.lbl_cn, self.lbl_src):
            lbl.configure(wraplength=width)

    def _setup_senses_tags(self, widget):
        widget.tag_configure("head", foreground=MUTED, font=self.f_sense_head, spacing1=4, spacing3=2)
        widget.tag_configure("pos", foreground=ACCENT, font=self.f_sense_pos)
        widget.tag_configure("poscode", foreground="#6b7686", font=self.f_small)
        widget.tag_configure("meaning", foreground=FG, font=self.f_sense,
                             lmargin1=10, lmargin2=10, spacing3=1)
        widget.tag_configure("formlabel", foreground=MUTED, font=self.f_form_label)
        widget.tag_configure("formvalue", foreground="#c9d3e0", font=self.f_form)

    def _on_senses_wheel(self, event, widget):
        widget.yview_scroll(int(-1 * (event.delta / 120)), "units")
        return "break"

    def _fill_senses_text(self, widget, word: dict):
        widget.config(state="normal")
        widget.delete("1.0", tk.END)
        senses = word.get("senses") or []
        forms = word.get("forms") or []
        pos_display = {
            "a": "adj", "n": "n", "v": "v", "vt": "vt", "vi": "vi", "adv": "adv",
            "prep": "prep", "conj": "conj", "pron": "pron", "num": "num", "art": "art",
            "aux": "aux", "interj": "interj", "abbr": "abbr", "other": "其他",
        }
        if senses:
            widget.insert("end", "词性释义\n", "head")
            for sense in senses:
                widget.insert("end", sense.get("label", "释义") + "  ", "pos")
                code = sense.get("pos", "")
                widget.insert("end", pos_display.get(code, code) + "\n", "poscode")
                meanings = sense.get("meanings") or []
                if meanings:
                    widget.insert("end", "  " + " · ".join(meanings) + "\n", "meaning")
        if forms:
            widget.insert("end", "词形变化\n", "head")
            for form in forms:
                widget.insert("end", form.get("label", "变形") + "：", "formlabel")
                widget.insert("end", " / ".join(form.get("values") or []) + "\n", "formvalue")
        if not senses and not forms:
            widget.insert("end", "暂无更多词性释义\n", "formlabel")
        widget.config(state="disabled")
        widget.yview_moveto(0)

    def _refresh_scope_buttons(self):
        for key, btn in getattr(self, "scope_buttons", {}).items():
            active = key == self.study_scope
            btn.configure(bg=ACCENT if active else CARD2,
                          fg="#ffffff" if active else MUTED)

    def change_study_scope(self, scope: str):
        if scope not in ("auto", "today", "yesterday", "learned", "all"):
            return
        self.study_scope = scope
        self.prog["settings"]["study_scope"] = scope
        store.save_progress(self.prog)
        self._refresh_scope_buttons()
        self.start_session("auto" if scope == "auto" else "scope")

    def _sync_scopes_from_settings(self):
        self.study_scope = self.prog["settings"].get("study_scope", "auto")
        if self.study_scope not in ("auto", "today", "yesterday", "learned", "all"):
            self.study_scope = "auto"
        self.quiz_scope = self.prog["settings"].get("quiz_scope", "all")
        if self.quiz_scope not in ("today", "all"):
            self.quiz_scope = "all"
        self._refresh_scope_buttons()
        self._refresh_quiz_scope_buttons()

    def refresh_study_status(self):
        s = store.summary(self.words, self.prog)
        daily = int(self.prog["settings"].get("daily_new", 20))
        remain_new = max(0, daily - s["today_new"])
        parts = [f"待复习 {s['due']}", f"新词可学 {remain_new}",
                 f"今日 新 {s['today_new']} / 复习 {s['today_review']} / 模糊 {s['today_hard']}",
                 f"正确率 {s['accuracy']:.0f}%"]
        self.lbl_status.config(text="    ".join(parts))
        if self.current_word:
            self.lbl_remain.config(text=f"本组剩余 {len(self.queue)} 张")
        else:
            self.lbl_remain.config(text="")

    def start_session(self, mode: str = "auto"):
        today = date.today()
        self.session_mode = mode
        if mode == "favorites":
            queue = store.favorite_words(self.words, self.prog)
            queue.sort(key=lambda w: ((self.prog["words"].get(w["word"]) or {}).get("due") or "", w.get("rank") or 0))
            self.session_source = "favorites"
            self.session_scope = "favorites"
        elif mode == "extra":
            queue = store.new_words(self.words, self.prog)[:10]
            self.session_source = "extra"
            self.session_scope = "extra"
        elif mode == "scope":
            queue = store.scope_words(self.words, self.prog, self.study_scope, today)
            self.session_source = "scope"
            self.session_scope = self.study_scope
        else:
            due = store.due_words(self.words, self.prog, today)
            new = store.new_words(self.words, self.prog)
            daily = int(self.prog["settings"].get("daily_new", 20))
            already = int(store.day_stats(self.prog, today).get("new", 0))
            queue = due + new[:max(0, daily - already)]
            self.session_source = "auto"
            self.session_scope = "auto"
        self.queue = list(queue)
        if not self.queue:
            self.show_completion(empty=True)
            return
        self.load_next_card()

    def restart_session(self):
        if self.session_source == "favorites":
            self.start_session("favorites")
        elif self.session_source == "extra":
            self.start_session("extra")
        elif self.session_source == "scope":
            self.start_session("scope")
        else:
            self.start_session("auto")

    def load_next_card(self):
        self.revealed = False
        if not self.queue:
            self.show_completion(empty=False)
            return
        self.current_word = self.queue.pop(0)
        self.show_word(self.current_word)
        self.refresh_study_status()

    def next_card(self):
        if self.current_page == "study" and self.current_word:
            self.load_next_card()

    def show_word(self, word: dict):
        self.lbl_word.config(text=word["word"], fg=FG)
        self.lbl_ipa.config(text=word.get("ipa", ""))
        self.lbl_hint.config(text="点击卡片或按空格查看释义 · 回车下一张")
        self.lbl_hint.pack(pady=34)
        self.back_frame.pack_forget()
        self.btn_reveal.grid()
        self.btn_fav.grid()
        self.grade_frame.grid_remove()
        self.completion_frame.grid_remove()
        fav = bool((self.prog["words"].get(word["word"]) or {}).get("fav"))
        self.btn_fav.config(text="★ 已收藏" if fav else "☆ 收藏", fg=AMBER if fav else FG)
        self.player.play_word(word["word"], self.accent)

    def replay_audio(self):
        if self.current_word:
            self.player.play_word(self.current_word["word"], self.accent)
        elif not self.player.replay():
            self.player.stop()

    def toggle_accent(self):
        self.accent = "uk" if self.accent == "us" else "us"
        self.prog["settings"]["accent"] = self.accent
        store.save_progress(self.prog)
        self.btn_accent.config(text=f"发音：{'英音' if self.accent == 'uk' else '美音'}")
        if self.current_word:
            self.player.play_word(self.current_word["word"], self.accent)

    def reveal_card(self):
        if not self.current_word or self.revealed:
            return
        word = self.current_word
        self.revealed = True
        self.lbl_hint.pack_forget()
        text = word.get("definition", "")
        if word.get("variant"):
            text += f"    （其他拼写：{word['variant']}）"
        self.lbl_def.config(text=text)
        self.lbl_sentence.config(text=word.get("sentence", ""))
        self.lbl_cn.config(text=word.get("sentence_cn", ""))
        self.lbl_src.config(text=word.get("sentence_src", ""))
        self._fill_senses_text(self.senses_text, word)
        self.back_frame.pack(fill="both", expand=True, pady=(4, 0))
        self.btn_reveal.grid_remove()
        self.grade_frame.grid()

    def grade_card(self, grade: str):
        if not self.revealed or not self.current_word:
            return
        word = self.current_word
        rec = store.ensure_record(self.prog, word["word"])
        first_time = int(rec.get("seen", 0) or 0) <= 0
        srs.review(rec, grade)
        store.mark_studied(self.prog, word["word"])
        day_args = {"new": 1 if first_time else 0, "review": 0 if first_time else 1}
        if grade == "again":
            rec["wrong"] = int(rec.get("wrong", 0) or 0) + 1
            store.update_day(self.prog, wrong=1, **day_args)
            self.queue.append(word)
        elif grade == "hard":
            rec["hard"] = int(rec.get("hard", 0) or 0) + 1
            store.update_day(self.prog, hard=1, **day_args)
            self.queue.append(word)
        else:
            rec["correct"] = int(rec.get("correct", 0) or 0) + 1
            store.update_day(self.prog, correct=1, **day_args)
        store.save_progress(self.prog)
        self.load_next_card()

    def toggle_fav(self):
        if not self.current_word:
            return
        rec = store.ensure_record(self.prog, self.current_word["word"])
        rec["fav"] = not rec.get("fav", False)
        store.save_progress(self.prog)
        self.btn_fav.config(text="★ 已收藏" if rec["fav"] else "☆ 收藏",
                            fg=AMBER if rec["fav"] else FG)

    def show_completion(self, empty: bool):
        self.current_word = None
        self.revealed = False
        n_new = store.new_words(self.words, self.prog)
        scope_labels = {"today": "当日", "yesterday": "昨日", "learned": "所学", "all": "全部", "auto": "自动计划"}
        if empty:
            if self.session_source == "favorites":
                title = "生词本为空"
                hint = "学习时点「☆ 收藏」即可加入生词本。"
            elif self.session_source == "scope":
                label = scope_labels.get(self.session_scope, "当前范围")
                title = f"{label}范围暂无单词"
                if self.session_scope == "today":
                    hint = "今天还没有学习或复习记录，先学几个词，或切换到其他范围。"
                elif self.session_scope == "yesterday":
                    hint = "昨天没有学习记录，可以切换到「当日」或「所学」。"
                elif self.session_scope == "learned":
                    hint = "还没有开始学习任何单词，请选择「自动计划」或「全部」。"
                else:
                    hint = "该范围暂时没有单词。"
            else:
                daily = int(self.prog["settings"].get("daily_new", 20))
                if daily <= 0:
                    hint = "今日新词上限为 0。可到「统计」页调高每日新词，或直接去测验。"
                elif n_new:
                    hint = "今日计划已达成，可以点「再学 10 个新词」继续，或去测验巩固。"
                else:
                    hint = "全部单词都已开始学习，休息一下或去测验巩固吧。"
                title = "暂无待学习的单词"
            self.lbl_word.config(text=title, fg=ACCENT)
        else:
            s = store.summary(self.words, self.prog)
            hint = (f"今日 新 {s['today_new']} · 复习 {s['today_review']} · "
                    f"模糊 {s['today_hard']} · 正确率 {s['accuracy']:.0f}%")
            self.lbl_word.config(text="本组学习完成", fg=GREEN)
        self.lbl_ipa.config(text="")
        self.lbl_hint.config(text=hint)
        self.lbl_hint.pack(pady=34)
        self.back_frame.pack_forget()
        self.btn_reveal.grid_remove()
        self.grade_frame.grid_remove()
        self.btn_fav.grid_remove()
        self.completion_frame.grid()

        self.btn_more_new.pack_forget()
        self.btn_restart.pack_forget()
        if self.session_source in ("auto", "extra") and n_new:
            self.btn_more_new.pack(side="left", padx=(0, 10), before=self.btn_go_quiz)
        if not empty and self.session_source in ("scope", "favorites"):
            self.btn_restart.config(
                text="重新复习生词本" if self.session_source == "favorites" else "重新复习本范围")
            self.btn_restart.pack(side="left", padx=(0, 10), before=self.btn_go_quiz)
        self.refresh_study_status()

    # ------------------------------------------------------------------- quiz
    def _build_quiz_page(self):
        page = tk.Frame(self.body, bg=BG)
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)
        self.quiz_page = page

        top = tk.Frame(page, bg=BG)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.lbl_score = tk.Label(top, text="", bg=BG, fg=MUTED, font=self.f_score)
        self.lbl_score.pack(side="left")

        quiz_scope_bar = tk.Frame(top, bg=BG)
        quiz_scope_bar.pack(side="left", padx=(18, 0))
        self.quiz_scope_buttons: dict[str, tk.Button] = {}
        for scope_key, scope_label in (("today", "今日单词"), ("all", "全部单词")):
            btn = flat_button(quiz_scope_bar, scope_label,
                              command=lambda k=scope_key: self.change_quiz_scope(k),
                              bg=CARD2, fg=MUTED, hover=CARD3, font=self.f_scope, padx=12, pady=5)
            btn.pack(side="left", padx=(0, 4))
            self.quiz_scope_buttons[scope_key] = btn

        self.btn_next = flat_button(top, "下一题  (回车)", command=self.quiz_next,
                                    bg=CARD2, fg=FG, hover=CARD3, font=self.f_body, padx=16, pady=7)
        self.btn_next.pack(side="right")

        card = tk.Frame(page, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.grid(row=1, column=0, sticky="nsew")
        card.pack_propagate(False)
        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill="both", expand=True, padx=40, pady=22)

        self.quiz_word = tk.Label(inner, text="", bg=CARD, fg=FG, font=self.f_word_mid)
        self.quiz_word.pack(pady=(2, 2))
        self.quiz_ipa = tk.Label(inner, text="", bg=CARD, fg=MUTED, font=self.f_ipa)
        self.quiz_ipa.pack()
        self.quiz_prompt = tk.Label(inner, text="选出正确的中文释义", bg=CARD, fg=MUTED, font=self.f_small)
        self.quiz_prompt.pack(pady=(6, 14))

        opts = tk.Frame(inner, bg=CARD)
        opts.pack(fill="both", expand=True)
        self.opt_buttons: list[tk.Button] = []
        for i in range(4):
            b = flat_button(opts, "", command=lambda idx=i: self.quiz_answer(idx),
                            bg=CARD2, fg=FG, font=self.f_body,
                            padx=18, pady=10, anchor="w", justify="left", wraplength=730)
            b.pack(fill="x", pady=4)
            b.bind("<Enter>", lambda _e, idx=i: self._quiz_hover(idx, True))
            b.bind("<Leave>", lambda _e, idx=i: self._quiz_hover(idx, False))
            self.opt_buttons.append(b)
        self.lbl_feedback = tk.Label(inner, text="", bg=CARD, fg=MUTED, font=self.f_body_bold)
        self.lbl_feedback.pack(pady=(10, 0))
        inner.bind("<Configure>", self._on_quiz_resize)

        return page

    def _on_quiz_resize(self, event):
        width = max(320, event.width - 40)
        for b in getattr(self, "opt_buttons", []):
            b.configure(wraplength=width)

    def _quiz_hover(self, index: int, entering: bool):
        if not self.quiz or self.quiz["answered"]:
            return
        if 0 <= index < len(self.opt_buttons):
            self.opt_buttons[index].config(bg=CARD3 if entering else CARD2)

    def _refresh_quiz_scope_buttons(self):
        for key, btn in getattr(self, "quiz_scope_buttons", {}).items():
            active = key == self.quiz_scope
            btn.configure(bg=ACCENT if active else CARD2,
                          fg="#ffffff" if active else MUTED)

    def change_quiz_scope(self, scope: str):
        if scope not in ("today", "all"):
            return
        self.quiz_scope = scope
        self.prog["settings"]["quiz_scope"] = scope
        store.save_progress(self.prog)
        self._refresh_quiz_scope_buttons()
        self.quiz_stats = {"correct": 0, "wrong": 0, "total": 0}
        self.quiz = None
        self.quiz_next()

    def _quiz_pool_for_scope(self) -> list[dict]:
        if self.quiz_scope == "today":
            pool = store.today_words(self.words, self.prog)
        else:
            pool = list(self.words)
        return [w for w in pool if w.get("definition")]

    def quiz_next(self):
        pool = self._quiz_pool_for_scope()
        if not pool:
            self.quiz = None
            self.quiz_word.config(text="今日暂无学习记录" if self.quiz_scope == "today" else "暂无可用单词")
            self.quiz_ipa.config(text="")
            self.quiz_prompt.config(
                text="先去学习页复习，或切换到「全部单词」" if self.quiz_scope == "today" else "请先导入词库")
            self.lbl_feedback.config(text="", fg=MUTED)
            for btn in self.opt_buttons:
                btn.config(text="", state="disabled", bg=CARD2, fg=MUTED, cursor="arrow")
            self._update_score()
            return
        word = random.choice(pool)
        correct = word["definition"]
        others = [d for d in self.definitions if d != correct]
        distractors = random.sample(others, 3)
        options = [correct] + distractors
        random.shuffle(options)
        self.quiz = {"word": word, "correct": correct, "options": options, "answered": False}
        self.quiz_word.config(text=word["word"])
        self.quiz_ipa.config(text=word.get("ipa", ""))
        self.quiz_prompt.config(text="选出正确的中文释义")
        self.lbl_feedback.config(text="")
        for i, btn in enumerate(self.opt_buttons):
            btn.config(text=f"{'ABCD'[i]}.  {options[i]}", bg=CARD2, fg=FG, state="normal", cursor="hand2")
        self._update_score()

    def quiz_answer(self, index: int):
        if not self.quiz or self.quiz["answered"]:
            return
        q = self.quiz
        q["answered"] = True
        chosen = q["options"][index]
        correct = q["correct"]
        ok = chosen == correct
        rec = store.ensure_record(self.prog, q["word"]["word"])
        if ok:
            rec["correct"] = int(rec.get("correct", 0) or 0) + 1
            self.quiz_stats["correct"] += 1
            store.update_day(self.prog, correct=1)
        else:
            rec["wrong"] = int(rec.get("wrong", 0) or 0) + 1
            self.quiz_stats["wrong"] += 1
            store.update_day(self.prog, wrong=1)
        self.quiz_stats["total"] += 1
        store.save_progress(self.prog)

        correct_idx = q["options"].index(correct)
        for j, btn in enumerate(self.opt_buttons):
            btn.config(bg=CARD2, fg=FG, cursor="arrow")
        self.opt_buttons[correct_idx].config(bg="#1f6f3d", fg="#eaffea")
        if not ok:
            self.opt_buttons[index].config(bg="#7a2727", fg="#ffecec")
            self.lbl_feedback.config(text=f"答错了，正确答案：{correct}", fg=RED)
        else:
            self.lbl_feedback.config(text="回答正确", fg=GREEN)
        self._update_score()

    def _update_score(self):
        s = self.quiz_stats
        acc = (s["correct"] / s["total"] * 100) if s["total"] else 0
        self.lbl_score.config(
            text=f"本轮 {s['total']} 题 · 正确 {s['correct']} · 错误 {s['wrong']} · 正确率 {acc:.0f}%")

    # -------------------------------------------------------------- favorites
    def _build_favorites_page(self):
        page = tk.Frame(self.body, bg=BG)
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)

        top = tk.Frame(page, bg=BG)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.lbl_fav_count = tk.Label(top, text="", bg=BG, fg=MUTED, font=self.f_small)
        self.lbl_fav_count.pack(side="left")
        flat_button(top, "复习生词本", command=self.review_favorites,
                    bg=ACCENT, fg="#ffffff", hover=ACCENT_DK, font=self.f_body_bold,
                    padx=18, pady=7).pack(side="right")

        body = tk.Frame(page, bg=BG)
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)

        list_wrap = tk.Frame(body, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        list_wrap.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.fav_list = tk.Listbox(list_wrap, bg=CARD, fg=FG, selectbackground=ACCENT,
                                   selectforeground="#ffffff", bd=0, highlightthickness=0,
                                   activestyle="none", font=self.f_body, exportselection=False)
        self.fav_list.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        sb = tk.Scrollbar(list_wrap, command=self.fav_list.yview, bg=CARD, troughcolor=CARD,
                          activebackground=CARD3, bd=0, highlightthickness=0, width=12)
        sb.pack(side="right", fill="y")
        self.fav_list.config(yscrollcommand=sb.set)
        self.fav_list.bind("<<ListboxSelect>>", self._on_fav_select)

        detail = tk.Frame(body, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        detail.grid(row=0, column=1, sticky="nsew")
        din = tk.Frame(detail, bg=CARD)
        din.pack(fill="both", expand=True, padx=24, pady=20)
        self.fav_word = tk.Label(din, text="", bg=CARD, fg=FG, font=self.f_word_mid)
        self.fav_word.pack(anchor="w")
        self.fav_ipa = tk.Label(din, text="", bg=CARD, fg=MUTED, font=self.f_ipa)
        self.fav_ipa.pack(anchor="w")
        self.fav_def = tk.Label(din, text="", bg=CARD, fg=FG, font=self.f_def, justify="left",
                                anchor="w", wraplength=420)
        self.fav_def.pack(anchor="w", fill="x", pady=(14, 8))

        self.fav_senses_wrap = tk.Frame(din, bg=CARD)
        self.fav_senses = tk.Text(
            self.fav_senses_wrap, height=4, bg=CARD, fg=FG, font=self.f_sense,
            wrap="word", bd=0, highlightthickness=0, padx=0, pady=0,
            insertbackground=CARD, selectbackground=CARD3, takefocus=0,
        )
        self.fav_senses.pack(side="left", fill="both", expand=True)
        fav_sb = tk.Scrollbar(self.fav_senses_wrap, command=self.fav_senses.yview, bg=CARD,
                              troughcolor=CARD, activebackground=CARD3, bd=0,
                              highlightthickness=0, width=10)
        fav_sb.pack(side="right", fill="y")
        self.fav_senses.config(yscrollcommand=fav_sb.set)
        self._setup_senses_tags(self.fav_senses)
        self.fav_senses.bind("<MouseWheel>", lambda e: self._on_senses_wheel(e, self.fav_senses))
        self.fav_senses_wrap.pack(fill="x", pady=(0, 8))

        self.fav_sentence = tk.Label(din, text="", bg=CARD, fg="#c9d3e0", font=self.f_sentence,
                                     justify="left", anchor="w", wraplength=420)
        self.fav_sentence.pack(anchor="w", fill="x")
        self.fav_cn = tk.Label(din, text="", bg=CARD, fg=MUTED, font=self.f_cn, justify="left",
                               anchor="w", wraplength=420)
        self.fav_cn.pack(anchor="w", fill="x")
        self.btn_unfav = flat_button(din, "取消收藏", command=self.unfav_selected,
                                     bg=CARD2, fg=FG, hover=CARD3, font=self.f_body, padx=16, pady=8)
        self.btn_unfav.pack(anchor="w", pady=(18, 0))
        detail.bind("<Configure>", self._on_fav_resize)

        return page

    def _on_fav_resize(self, event):
        width = max(260, event.width - 70)
        for lbl in (self.fav_def, self.fav_sentence, self.fav_cn):
            lbl.configure(wraplength=width)

    def refresh_favorites(self):
        self.fav_items = store.favorite_words(self.words, self.prog)
        self.fav_list.delete(0, tk.END)
        for w in self.fav_items:
            definition = w.get("definition", "")
            if len(definition) > 24:
                definition = definition[:24] + "…"
            self.fav_list.insert(tk.END, f"{w['word']}    {definition}")
        self.lbl_fav_count.config(text=f"共 {len(self.fav_items)} 个收藏词")
        if self.fav_items:
            self.fav_list.selection_set(0)
            self._show_fav_detail(self.fav_items[0])
        else:
            self.fav_current = None
            self.fav_word.config(text="生词本为空")
            self.fav_ipa.config(text="")
            self.fav_def.config(text="学习时点「☆ 收藏」即可加入生词本。")
            self.fav_sentence.config(text="")
            self.fav_cn.config(text="")
            self._fill_senses_text(self.fav_senses, {})

    def _on_fav_select(self, _event):
        sel = self.fav_list.curselection()
        if not sel:
            return
        if sel[0] < len(self.fav_items):
            self._show_fav_detail(self.fav_items[sel[0]])

    def _show_fav_detail(self, word: dict):
        self.fav_current = word
        self.fav_word.config(text=word["word"])
        self.fav_ipa.config(text=word.get("ipa", ""))
        self.fav_def.config(text=word.get("definition", ""))
        self._fill_senses_text(self.fav_senses, word)
        self.fav_sentence.config(text=word.get("sentence", ""))
        self.fav_cn.config(text=word.get("sentence_cn", ""))

    def review_favorites(self):
        if not store.favorite_words(self.words, self.prog):
            messagebox.showinfo("生词本", "生词本还是空的，先去学习页收藏几个单词吧。")
            return
        self.start_session("favorites")
        self.show_page("study")

    def unfav_selected(self):
        if not self.fav_current:
            return
        rec = store.ensure_record(self.prog, self.fav_current["word"])
        rec["fav"] = False
        store.save_progress(self.prog)
        self.refresh_favorites()
        self.refresh_study_status()

    # ------------------------------------------------------------------ stats
    def _build_stats_page(self):
        page = tk.Frame(self.body, bg=BG)
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)

        cards = tk.Frame(page, bg=BG)
        cards.grid(row=0, column=0, sticky="ew")
        for i in range(4):
            cards.grid_columnconfigure(i, weight=1, uniform="card")
        self.stat_values = {}
        titles = (("learned", "已学单词"), ("due", "待复习"), ("favorites", "生词本"), ("streak", "连续学习天数"))
        for i, (key, title) in enumerate(titles):
            box = tk.Frame(cards, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
            box.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 10, 0))
            pad = tk.Frame(box, bg=CARD)
            pad.pack(fill="both", expand=True, padx=18, pady=14)
            tk.Label(pad, text=title, bg=CARD, fg=MUTED, font=self.f_small).pack(anchor="w")
            val = tk.Label(pad, text="0", bg=CARD, fg=FG, font=self.f_stat)
            val.pack(anchor="w")
            self.stat_values[key] = val

        chart_wrap = tk.Frame(page, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        chart_wrap.grid(row=1, column=0, sticky="nsew", pady=12)
        self.lbl_chart_title = tk.Label(chart_wrap, text="近 7 天学习量（蓝色新词 / 绿色复习）", bg=CARD, fg=MUTED,
                                        font=self.f_small)
        self.lbl_chart_title.pack(anchor="w", padx=16, pady=(10, 0))
        self.chart = tk.Canvas(chart_wrap, bg=CARD, highlightthickness=0, height=170)
        self.chart.pack(fill="both", expand=True, padx=12, pady=(4, 10))
        self.chart.bind("<Configure>", lambda _e: self.draw_chart())

        bottom = tk.Frame(page, bg=BG)
        bottom.grid(row=2, column=0, sticky="ew")
        bottom.grid_columnconfigure(1, weight=1)

        settings = tk.Frame(bottom, bg=BG)
        settings.grid(row=0, column=0, sticky="w")
        tk.Label(settings, text="每日新词上限", bg=BG, fg=MUTED, font=self.f_small).pack(side="left", padx=(0, 8))
        self.spin_daily = tk.Spinbox(settings, from_=0, to=200, width=5, font=self.f_body,
                                     bg=CARD, fg=FG, buttonbackground=CARD2, insertbackground=FG,
                                     relief="flat", highlightthickness=1, highlightbackground=BORDER)
        self.spin_daily.pack(side="left", padx=(0, 8))
        flat_button(settings, "保存", command=self.save_daily_new, bg=CARD2, fg=FG,
                    hover=CARD3, font=self.f_body, padx=14, pady=5).pack(side="left")

        tools = tk.Frame(bottom, bg=BG)
        tools.grid(row=0, column=2, sticky="e")
        flat_button(tools, "导出进度", command=self.export_progress, bg=CARD2, fg=FG,
                    hover=CARD3, font=self.f_body, padx=14, pady=6).pack(side="left", padx=(0, 8))
        flat_button(tools, "导入进度", command=self.import_progress, bg=CARD2, fg=FG,
                    hover=CARD3, font=self.f_body, padx=14, pady=6).pack(side="left", padx=(0, 8))
        flat_button(tools, "重置进度", command=self.reset_progress, bg="#3a2226", fg="#ff9b9b",
                    hover="#4a2a2f", font=self.f_body, padx=14, pady=6).pack(side="left")

        tk.Label(page, text="词库：exam-data/CETVocabulary · 释义：ECDICT (MIT) · 发音：ismartcoding/endict",
                 bg=BG, fg="#5d6775", font=self.f_src).grid(row=3, column=0, sticky="w", pady=(8, 0))

        return page

    def refresh_stats(self):
        s = store.summary(self.words, self.prog)
        self.stat_values["learned"].config(text=str(s["learned"]))
        self.stat_values["due"].config(text=str(s["due"]))
        self.stat_values["favorites"].config(text=str(s["favorites"]))
        self.stat_values["streak"].config(text=f"{s['streak']} 天")
        self.lbl_chart_title.config(
            text=(f"近 7 天学习量（蓝色新词 / 绿色复习） · 今日 新 {s['today_new']} / "
                  f"复习 {s['today_review']} / 模糊 {s['today_hard']} · 正确率 {s['accuracy']:.0f}%"))
        self.small_stats = s
        try:
            self.spin_daily.delete(0, tk.END)
            self.spin_daily.insert(0, str(int(self.prog["settings"].get("daily_new", 20))))
        except tk.TclError:
            pass
        self.draw_chart()

    def draw_chart(self):
        if not hasattr(self, "chart"):
            return
        canvas = self.chart
        canvas.delete("all")
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        if width < 60 or height < 60:
            return
        today = date.today()
        days = [today - timedelta(days=i) for i in range(6, -1, -1)]
        rows = []
        for d in days:
            rec = self.prog["days"].get(d.isoformat()) or {}
            rows.append((d, int(rec.get("new", 0)), int(rec.get("review", 0))))
        maximum = max([n + r for _d, n, r in rows] + [1])
        top, bottom = 18, height - 26
        usable = max(20, bottom - top)
        slot = width / 7
        bar_w = min(46, slot * 0.52)
        for i, (d, new, review) in enumerate(rows):
            cx = slot * i + slot / 2
            x0, x1 = cx - bar_w / 2, cx + bar_w / 2
            total = new + review
            new_h = new / maximum * usable
            rev_h = review / maximum * usable
            y = bottom
            if new_h > 0:
                canvas.create_rectangle(x0, y - new_h, x1, y, fill=ACCENT, outline="")
                y -= new_h
            if rev_h > 0:
                canvas.create_rectangle(x0, y - rev_h, x1, y, fill=GREEN, outline="")
                y -= rev_h
            if total == 0:
                canvas.create_line(x0, bottom, x1, bottom, fill=BORDER)
            if total > 0:
                canvas.create_text(cx, max(top - 2, y - 8), text=str(total), fill=MUTED, font=self.f_src)
            canvas.create_text(cx, height - 10, text=d.strftime("%m/%d"), fill=MUTED, font=self.f_src)

    def save_daily_new(self):
        try:
            value = int(float(self.spin_daily.get()))
        except (tk.TclError, ValueError):
            messagebox.showwarning("设置", "请输入 0 到 200 之间的整数。")
            return
        value = max(0, min(200, value))
        self.prog["settings"]["daily_new"] = value
        store.save_progress(self.prog)
        self.spin_daily.delete(0, tk.END)
        self.spin_daily.insert(0, str(value))
        self.refresh_study_status()

    def export_progress(self):
        path = filedialog.asksaveasfilename(
            title="导出学习进度", defaultextension=".json",
            initialfile=f"cet6_progress_{date.today():%Y%m%d}.json",
            filetypes=[("JSON 文件", "*.json")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.prog, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("导出成功", f"进度已保存到：\n{path}")
        except OSError as exc:
            messagebox.showerror("导出失败", str(exc))

    def import_progress(self):
        path = filedialog.askopenfilename(title="导入学习进度",
                                          filetypes=[("JSON 文件", "*.json")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if not isinstance(loaded, dict) or not isinstance(loaded.get("words"), dict):
                raise ValueError("文件格式不正确")
        except (OSError, ValueError) as exc:
            messagebox.showerror("导入失败", f"无法读取进度文件：\n{exc}")
            return
        if not messagebox.askyesno("导入进度", "导入将覆盖当前学习进度，确定继续吗？"):
            return
        self.prog = loaded
        self.prog.setdefault("settings", dict(store.DEFAULT_SETTINGS))
        self.prog.setdefault("days", {})
        self.prog["settings"] = {**store.DEFAULT_SETTINGS, **(self.prog.get("settings") or {})}
        store.save_progress(self.prog)
        self._sync_scopes_from_settings()
        self.quiz = None
        self.start_session("auto" if self.study_scope == "auto" else "scope")
        self.refresh_all()

    def reset_progress(self):
        if not messagebox.askyesno("重置进度", "将清空所有学习记录、收藏和统计，此操作不可撤销。确定重置吗？"):
            return
        self.prog = store.empty_progress()
        store.save_progress(self.prog)
        self._sync_scopes_from_settings()
        self.quiz = None
        self.start_session("auto")
        self.refresh_all()
        self.show_page("study")

    def refresh_all(self):
        self.refresh_study_status()
        self.refresh_favorites()
        self.refresh_stats()

    # ------------------------------------------------------------------ close
    def on_close(self):
        try:
            self.player.shutdown()
        except Exception:
            pass
        try:
            store.save_progress(self.prog)
        finally:
            self.root.destroy()


def main():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    try:
        root.tk.call("tk", "scaling", root.winfo_fpixels("1i") / 72.0)
    except tk.TclError:
        pass
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
