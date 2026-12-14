import urllib.parse
import httpx
import flet as ft

# Базовый адрес вашего сервера (замените на ваш адрес с Render)
BASE_URL = "https://english-trainer-api-d80q.onrender.com"

def main(page: ft.Page):
    page.title = "English Voice Trainer"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    is_recording = False
    audio_path = "user_answer.wav"

    audio_recorder = ft.AudioRecorder(
        audio_encoder=ft.AudioEncoder.WAV
    )
    page.overlay.append(audio_recorder)

    tts_player = ft.Audio(
        src="https://github.com",
        autoplay=False
    )
    page.overlay.append(tts_player)

    level_dropdown = ft.Dropdown(
        label="Уровень",
        value="B1",
        width=165,
        options=[
            ft.dropdown.Option("A1", "A1 (Beginner)"),
            ft.dropdown.Option("A2", "A2 (Elementary)"),
            ft.dropdown.Option("B1", "B1 (Intermediate)"),
            ft.dropdown.Option("B2", "B2 (Upper-Intermediate)"),
            ft.dropdown.Option("C1", "C1 (Advanced)"),
        ],
    )

    topic_dropdown = ft.Dropdown(
        label="Тема",
        value="Daily life and hobbies",
        width=210,
        options=[
            ft.dropdown.Option("Daily life and hobbies", "Повседневная жизнь и хобби"),
            ft.dropdown.Option("Travel and culture", "Путешествия и культура"),
            ft.dropdown.Option("Work, career and job interviews", "Работа и собеседование"),
            ft.dropdown.Option("IT, programming and technology", "IT и технологии"),
            ft.dropdown.Option("Movies, books and entertainment", "Кино, книги и отдых"),
            ft.dropdown.Option("Health, sport and lifestyle", "Здоровье и спорт"),
            ft.dropdown.Option("Food and cooking", "Еда и кулинария"),
            ft.dropdown.Option("Any random interesting topic", "Случайная тема"),
        ],
    )

    voice_dropdown = ft.Dropdown(
        label="Акцент",
        value="en-US-JennyNeural",
        width=165,
        options=[
            ft.dropdown.Option("en-US-JennyNeural", "США (Жен.)"),
            ft.dropdown.Option("en-US-GuyNeural", "США (Муж.)"),
            ft.dropdown.Option("en-GB-SoniaNeural", "Британия (Жен.)"),
            ft.dropdown.Option("en-GB-RyanNeural", "Британия (Муж.)"),
        ],
    )

    question_text = ft.Text(
        value="What did you do last weekend?",
        size=20,
        weight=ft.FontWeight.BOLD,
        color=ft.Colors.BLUE_900
    )

    status_text = ft.Text("Нажмите кнопку ниже и ответьте на вопрос вслух", color=ft.Colors.GREY_700)
    progress_ring = ft.ProgressRing(visible=False)
    
    recognized_box = ft.Container(
        content=ft.Column([
            ft.Text("Вы сказали:", weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_700),
            ft.Text("", italic=True)
        ]),
        bgcolor=ft.Colors.BLUE_50,
        padding=15,
        border_radius=10,
        visible=False
    )

    feedback_markdown = ft.Markdown(
        value="",
        selectable=True,
        extension_set=ft.MarkdownExtensionSet.GITHUB_WEB
    )

    def play_question(e=None):
        encoded_text = urllib.parse.quote(question_text.value)
        tts_player.src = f"{BASE_URL}/tts?text={encoded_text}&voice={voice_dropdown.value}"
        tts_player.autoplay = True
        tts_player.update()
        status_text.value = "🔊 Воспроизвожу вопрос..."
        page.update()

    speak_btn = ft.IconButton(
        icon=ft.Icons.VOLUME_UP,
        icon_color=ft.Colors.BLUE_700,
        tooltip="Прослушать вопрос",
        on_click=play_question
    )

    async def fetch_new_question(e=None):
        next_btn.disabled = True
        record_btn.disabled = True
        speak_btn.disabled = True
        level_dropdown.disabled = True
        topic_dropdown.disabled = True
        progress_ring.visible = True
        recognized_box.visible = False
        feedback_markdown.value = ""
        status_text.value = f"Генерирую вопрос ({level_dropdown.value})..."
        page.update()

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{BASE_URL}/generate-question",
                    params={
                        "level": level_dropdown.value,
                        "topic": topic_dropdown.value
                    }
                )
            if response.status_code == 200:
                question_text.value = response.json()["question"]
                status_text.value = "Новый вопрос готов! Можно прослушать или сразу ответить."
            else:
                status_text.value = f"Ошибка генерации: {response.status_code}"
        except Exception as ex:
            status_text.value = f"Ошибка соединения с сервером: {ex}"
        finally:
            next_btn.disabled = False
            record_btn.disabled = False
            speak_btn.disabled = False
            level_dropdown.disabled = False
            topic_dropdown.disabled = False
            progress_ring.visible = False
            page.update()

    level_dropdown.on_change = fetch_new_question
    topic_dropdown.on_change = fetch_new_question

    async def toggle_record(e):
        nonlocal is_recording

        if not is_recording:
            has_permission = await audio_recorder.has_permission_async()
            if not has_permission:
                status_text.value = "Нет доступа к микрофону! Разрешите запись в настройках."
                page.update()
                return

            is_recording = True
            record_btn.text = "Остановить и проверить"
            record_btn.icon = ft.Icons.STOP
            record_btn.bgcolor = ft.Colors.RED_600
            next_btn.disabled = True
            speak_btn.disabled = True
            level_dropdown.disabled = True
            topic_dropdown.disabled = True
            status_text.value = "🔴 Идет запись... Говорите по-английски"
            recognized_box.visible = False
            feedback_markdown.value = ""
            page.update()

            await audio_recorder.start_recording_async(audio_path)
        else:
            is_recording = False
            record_btn.text = "Записать ответ"
            record_btn.icon = ft.Icons.MIC
            record_btn.bgcolor = ft.Colors.BLUE_600
            record_btn.disabled = True
            progress_ring.visible = True
            status_text.value = "⏳ Распознаю речь и проверяю ошибки..."
            page.update()

            saved_path = await audio_recorder.stop_recording_async()

            try:
                async with httpx.AsyncClient(timeout=60.0) as client:
                    with open(saved_path, "rb") as f:
                        files = {"audio": ("answer.wav", f, "audio/wav")}
                        data = {"question": question_text.value}
                        response = await client.post(f"{BASE_URL}/analyze", data=data, files=files)

                if response.status_code == 200:
                    result = response.json()
                    recognized_box.content.controls[1].value = f'"{result["recognized_text"]}"'
                    recognized_box.visible = True
                    feedback_markdown.value = result["feedback"]
                    status_text.value = "✅ Анализ завершен!"
                else:
                    status_text.value = f"Ошибка сервера: {response.status_code} - {response.text}"

            except Exception as ex:
                status_text.value = f"Ошибка соединения: {ex}"

            finally:
                record_btn.disabled = False
                next_btn.disabled = False
                speak_btn.disabled = False
                level_dropdown.disabled = False
                topic_dropdown.disabled = False
                progress_ring.visible = False
                page.update()

    record_btn = ft.ElevatedButton(
        text="Записать ответ",
        icon=ft.Icons.MIC,
        bgcolor=ft.Colors.BLUE_600,
        color=ft.Colors.WHITE,
        height=50,
        on_click=toggle_record
    )

    next_btn = ft.OutlinedButton(
        text="Другой вопрос",
        icon=ft.Icons.REFRESH,
        height=50,
        on_click=fetch_new_question
    )

    page.add(
        ft.Text("AI English Speaking Coach", size=24, weight=ft.FontWeight.BOLD),
        ft.Row([level_dropdown, topic_dropdown, voice_dropdown], wrap=True, spacing=10),
        ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Text("Вопрос:", size=14, color=ft.Colors.GREY_600),
                    speak_btn
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                question_text,
            ]),
            padding=15,
            bgcolor=ft.Colors.GREY_100,
            border_radius=10,
            width=float("inf")
        ),
        ft.Row([record_btn, next_btn], wrap=True, spacing=10),
        ft.Row([progress_ring, status_text], wrap=True),
        recognized_box,
        ft.Container(content=feedback_markdown, padding=10)
    )

ft.app(target=main)
