import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import anti_slop_audit as asa


class AntiSlopAuditTests(unittest.TestCase):
    def test_clean_high_burstiness_prose_passes(self):
        clean = (
            "We cut churn by 4.2 points in Q3. "
            "Why? Because onboarding took 19 minutes instead of 3, and half of new buyers dropped off before uploading their first CSV file. "
            "Fixing that single step paid back the engineering sprint in eleven days. "
            "Stop adding features. Fix the leak first. "
            "Next Monday, support and engineering will audit the remaining 120 stalled accounts."
        )
        res = asa.audit_text(clean)
        self.assertEqual(res["slop_score"], 0)
        self.assertEqual(res["grade"], "CLEAN")
        self.assertGreaterEqual(res["burstiness_cv"], 0.30)

    def test_ru_en_slop_and_bold_bullets_caught(self):
        sloppy = """
        В современном мире важно отметить, что наш продукт — это не просто инструмент, а ключевой поворотный момент.
        Эксперты считают, что бесшовная интеграция позволит раскрыть весь потенциал.
        - **Скорость:** Быстрая работа системы.
        - **Надёжность:** Высокая стабильность работы.
        - **Качество:** Отличный уровень сервиса.
        - **Масштаб:** Готовность к росту нагрузки.
        - **Удобство:** Простой интерфейс для всех.
        - **Безопасность:** Защита всех данных клиента.
        В заключение стоит отметить, что это paradigm shift and a testament to our evolving landscape.
        """
        res = asa.audit_text(sloppy)
        self.assertGreater(res["slop_score"], 35)
        self.assertEqual(res["grade"], "SLOP")
        rules = {f["rule"] for f in res["findings"]}
        self.assertIn("cliche", rules)
        self.assertIn("bold_bullet_symmetry", rules)

    def test_ui_slop_detection_and_clean_ui(self):
        slop_ui = """
        <style>body { font-family: 'Inter', sans-serif; } @keyframes pulse { 0% { opacity: 1; } }</style>
        <div class="bg-gradient-to-r from-purple-600 to-indigo-600">
          <div class="rounded-lg shadow p-4">Card 1</div>
          <div class="rounded-lg shadow p-4">Card 2</div>
          <div class="rounded-lg shadow p-4">Card 3</div>
          <div class="rounded-lg shadow p-4">Card 4</div>
        </div>
        """
        res_bad = asa.audit_ui(slop_ui)
        self.assertGreater(res_bad["slop_score"], 35)
        rules = {f["rule"] for f in res_bad["findings"]}
        self.assertIn("font_monoculture", rules)
        self.assertIn("purple_gradient_slop", rules)
        self.assertIn("uniform_card_syndrome", rules)
        self.assertIn("missing_reduced_motion", rules)

        clean_ui = """
        <style>
          h1 { font-family: 'Fraunces', serif; }
          body { font-family: 'IBM Plex Sans', sans-serif; }
          @media (prefers-reduced-motion: reduce) { * { animation: none; } }
        </style>
        <main>
          <section class="hero"><h1>Revenue Ledger</h1></section>
          <div data-state="empty">No records yet.</div>
        </main>
        """
        res_ok = asa.audit_ui(clean_ui)
        self.assertEqual(res_ok["slop_score"], 0)
        self.assertEqual(res_ok["grade"], "CLEAN")

    def test_cli_exit_code_on_slop_file(self):
        script = os.path.join(ROOT, "scripts", "anti_slop_audit.py")
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "slop.md")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write("It is important to note that we must delve into this paradigm shift and seamlessly unlock the full potential in conclusion.\n")
            proc = subprocess.run([sys.executable, script, "--file", p, "--max-slop", "20"], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("SLOP", proc.stdout)

    def test_catches_empty_closers_ai_traces_and_emoji_lists(self):
        doc = """
        🚀 Пункт один на стыке технологий.
        🔥 Пункт два с отличным результатом.
        💡 Пункт три для роста бизнеса.
        ✅ Пункт четыре сгенерировано ИИ.
        Надеюсь, это поможет! Дайте знать, если нужно что-то ещё.
        """
        res = asa.audit_text(doc)
        rules = {f["rule"] for f in res["findings"]}
        self.assertIn("emoji_bullet_slop", rules)
        self.assertIn("cliche", rules)
        self.assertGreater(res["slop_score"], 20)

    def test_keyboard_native_check_and_doc_profile_exemption(self):
        msg = "Привет — вот «план» → шаг 1… срок ≤ 5 дней."
        res_human = asa.audit_text(msg, profile="human")
        self.assertIn("non_keyboard_unicode", {f["rule"] for f in res_human["findings"]})

        # Word/Excel/PDF formatted doc profile exempts standard typography
        res_doc = asa.audit_text(msg, profile="doc")
        self.assertNotIn("non_keyboard_unicode", {f["rule"] for f in res_doc["findings"]})

        # Zero-width invisible chars are ALWAYS caught even in doc profile
        res_inv = asa.audit_text("Clean\u200b text", profile="doc")
        self.assertIn("invisible_unicode", {f["rule"] for f in res_inv["findings"]})

    def test_fix_converts_non_keyboard_unicode_preserving_code(self):
        raw = "План — «тест» → итог…\n```\nconst arrow = '→';\n```\n"
        fixed = asa.fix_keyboard_typography(raw)
        self.assertIn('План - "тест" -> итог...', fixed)
        self.assertIn("const arrow = '→';", fixed)

    def test_single_emdash_3bullet_triad_and_text_cli_fix(self):
        # Single em-dash in human chat draft must be caught
        res_dash = asa.audit_text("Привет — глянь файл.", profile="human")
        self.assertIn("non_keyboard_unicode", {f["rule"] for f in res_dash["findings"]})

        # 3-bullet bold triad + new RU cliches must be caught
        triad = (
            "Давай разберём, таким образом комплексный подход играет важную роль:\n"
            "- **Пункт 1:** Описание один.\n"
            "- **Пункт 2:** Описание два.\n"
            "- **Пункт 3:** Описание три.\n"
        )
        res_triad = asa.audit_text(triad, profile="human")
        rules = {f["rule"] for f in res_triad["findings"]}
        self.assertIn("bold_bullet_symmetry", rules)
        self.assertIn("cliche", rules)

        # --text --fix --json cleans without needing a file
        script = os.path.join(ROOT, "scripts", "anti_slop_audit.py")
        proc = subprocess.run(
            [sys.executable, script, "--text", "Привет — вот «файл»", "--fix", "--json"],
            check=True, capture_output=True, text=True,
        )
        import json
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["slop_score"], 0)
        self.assertEqual(payload["cleaned_text"], 'Привет - вот "файл"')

    def test_chat_profile_catches_robo_tone_and_memo_structure(self):
        robo_chat = (
            "Принял, спасибо! В реестре юристов его не было, добавлю в общую базу.\n"
            "1. Свежие документы:\n"
            "- Семей, нужно актуализировать!\n"
            "2. Требуется обновление:\n"
            "- Алматы, старое письмо."
        )
        res_bad = asa.audit_text(robo_chat, profile="chat")
        rules = {f["rule"] for f in res_bad["findings"]}
        self.assertIn("chat_robo_opener", rules)
        self.assertIn("chat_bureaucratic_filler", rules)
        self.assertIn("chat_memo_structure", rules)
        self.assertIn("chat_exclamation_slop", rules)
        self.assertGreater(res_bad["slop_score"], 35)

        human_chat = "ок, спасибо. передам Малике, она сама напишет Артуру по доступу и скинет по данным"
        res_ok = asa.audit_text(human_chat, profile="chat")
        self.assertEqual(res_ok["slop_score"], 0)
        self.assertEqual(res_ok["grade"], "CLEAN")

    def test_catches_staccato_triad_label_wall_and_engagement_bait(self):
        linkedin_slop = (
            "No pip install. No vector DB. No API keys.\n"
            "- Metric A: 100\n"
            "- Metric B: 200\n"
            "- Metric C: 300\n"
            "- Metric D: 400\n"
            "Curious what your numbers look like. Drop your savings below."
        )
        res = asa.audit_text(linkedin_slop, profile="human")
        rules = {f["rule"] for f in res["findings"]}
        self.assertIn("staccato_triad", rules)
        self.assertIn("label_bullet_wall", rules)
        self.assertIn("engagement_bait_closer", rules)
        self.assertGreater(res["slop_score"], 25)

    def test_chat_catches_ticket_id_parens_and_inline_date(self):
        overcited = "По DS-613 делаем фото (2-4 кадра с разных ракурсов), как писали 17.12."
        res_bad = asa.audit_text(overcited, profile="chat")
        rules = {f["rule"] for f in res_bad["findings"]}
        self.assertIn("chat_ticket_id", rules)
        self.assertIn("chat_paren_overload", rules)
        self.assertIn("chat_inline_date", rules)

        real_human = "Да, сейчас упор на фото. Те поля были для варианта без них, в эту задачу их не закладываем. Если потом понадобятся, добавим отдельно."
        res_ok = asa.audit_text(real_human, profile="chat")
        self.assertEqual(res_ok["slop_score"], 0)
        self.assertEqual(res_ok["grade"], "CLEAN")

    def test_chat_catches_pronoun_mix_double_address_meta_intro_status_and_repeat_tic(self):
        bad_chat = (
            "Коллеги, два коротких вопроса:\n"
            "@Monti0110 Манат, подскажи как там дела по обновленному файлу и когда вам удобно скинуть пж"
        )
        res = asa.audit_text(bad_chat, profile="chat", recent_texts=["скинь пж сюда ссылку"])
        rules = {f["rule"] for f in res["findings"]}
        self.assertIn("chat_meta_intro", rules)
        self.assertIn("chat_double_address", rules)
        self.assertIn("chat_ai_status_opener", rules)
        self.assertIn("chat_pronoun_mix", rules)
        self.assertIn("chat_repeat_tic", rules)

    def test_report_catches_hr_cliches_paren_numbering_single_quotes_and_label_wall(self):
        report_slop = (
            "Интервьюер: Абылай\n"
            "Собеседник: Арман\n"
            "Дата: 02.01.2027\n"
            "Обоснование оценки: системный ответ про 'единый источник правды'.\n"
            "Зона роста: нужен процесс (1) бриф (2) ревью (3) запуск."
        )
        res = asa.audit_text(report_slop, profile="doc")
        rules = {f["rule"] for f in res["findings"]}
        self.assertIn("cliche", rules)
        self.assertIn("inline_paren_numbering", rules)
        self.assertIn("single_quoted_ru", rules)
        self.assertIn("plain_label_paragraph_wall", rules)
        self.assertGreater(res["slop_score"], 35)


if __name__ == "__main__":
    unittest.main()
