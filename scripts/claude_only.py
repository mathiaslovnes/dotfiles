#!/usr/bin/env python3
"""Make AI Language Explainer Claude-only: no OpenAI text/TTS code paths, Claude labels,
Claude model list, config keys api_key/model/prompt (old ones migrated on load)."""
import glob, os, sys

os.chdir(os.path.expanduser(sys.argv[1]))


def load(p):
    return open(p, encoding="utf-8").read()


def save(p, s):
    open(p, "w", encoding="utf-8").write(s)


def rep(s, a, b, p):
    assert s.count(a) == 1, f"{p}: expected 1 match, found {s.count(a)}: {a[:70]!r}"
    return s.replace(a, b)


def cut(s, start, end, p):
    assert start in s, f"{p}: start marker missing: {start[:50]!r}"
    i = s.index(start)
    j = s.index(end, i)
    return s[:i] + s[j:]


# ---- api_handler.py ----
p = "api_handler.py"; s = load(p)
s = s.replace('# OpenAI API Endpoints\nOPENAI_CHAT_URL = "https://api.openai.com/v1/chat/completions"\n\n', '')
s = s.replace('# Anthropic (Claude) API - used when the model name starts with "claude"\n', '# Claude API\n')
s = cut(s, "# OpenAI API\ndef process_with_openai", "def check_voicevox_running", p)
s = cut(s, "# OpenAI TTS generation\n", "# AivisSpeech TTS voices\n", p)
s = rep(s, '''    if engine == "OpenAI TTS":
        speed = CONFIG.get("openai_tts_speed", 1.0)
        return generate_audio_openai_tts(api_key, text, CONFIG.get("openai_tts_voice", "alloy"), speed)
''', '', p)
s = rep(s, "def process_with_claude(api_key, prompt, model):",
        'def generate_explanation(api_key, prompt, model="claude-haiku-5-5"):', p)
save(p, s)

# ---- alx/config.py ----
p = "alx/config.py"; s = load(p)
s = rep(s, '    # === OpenAI/Text Generation Settings ===\n    "openai_key": "",\n    "openai_model": "gpt-4.1",\n    "gpt_prompt": (',
        '    # === Text Generation (Claude) ===\n    "api_key": "",\n    "model": "claude-haiku-5-5",\n    "prompt": (', p)
s = rep(s, '    "tts_engine": "OpenAI TTS",\n', '    "tts_engine": "AivisSpeech",\n', p)
s = rep(s, '    "openai_tts_voice": "alloy",\n    "openai_tts_speed": 1.0,\n', '', p)
s = rep(s, '''    for key, value in user.items():
        if key not in defaults:
            CONFIG[key] = value

    debug_log(f"Final merged config: {CONFIG}")
''', '''    for key, value in user.items():
        if key not in defaults:
            CONFIG[key] = value

    # settings from the OpenAI version of this add-on -> Claude-only names
    migrated = False
    for old, new in (("openai_key", "api_key"), ("openai_model", "model"), ("gpt_prompt", "prompt")):
        if old in CONFIG:
            value = CONFIG.pop(old)
            if value and not user.get(new):
                CONFIG[new] = value
            migrated = True
    for old in ("openai_tts_voice", "openai_tts_speed"):
        if CONFIG.pop(old, None) is not None:
            migrated = True
    if CONFIG.get("tts_engine") == "OpenAI TTS":
        CONFIG["tts_engine"] = "AivisSpeech"
        migrated = True
    if migrated:
        save_config()

    debug_log(f"Final merged config: {CONFIG}")
''', p)
save(p, s)

# ---- alx/ui/config_dialog.py ----
p = "alx/ui/config_dialog.py"; s = load(p)
s = rep(s, 'QLabel("OpenAI API Key:")', 'QLabel("Claude API Key:")', p)
s = rep(s, '''            "claude-haiku-5-5",
            "claude-sonnet-5-5",
            "gpt-4.1",
            "gpt-4.1-mini",
            "gpt-4.1-nano", 
            "gpt-4o",
            "gpt-4o-mini",
            "gpt-3.5-turbo"
        ])
        self.model_dropdown.setCurrentText("gpt-4.1")''', '''            "claude-haiku-5-5",
            "claude-sonnet-5-5",
            "claude-opus-5-5",
        ])
        self.model_dropdown.setCurrentText("claude-haiku-5-5")''', p)
s = rep(s, 'QLabel("gpt-4.1 is recommended as it obeys the prompt well and is reasonably cheap.")',
        'QLabel("claude-haiku-5-5 is the cheapest and fine for most words; claude-sonnet-5-5 handles nuance (idioms, set phrases) better.")', p)
s = rep(s, '"VoiceVox", "ElevenLabs", "OpenAI TTS", "AivisSpeech"', '"AivisSpeech", "VoiceVox", "ElevenLabs"', p)
s = cut(s, "        # OpenAI TTS subpanel\n", "        # AivisSpeech subpanel\n", p)
s = rep(s, '''        self.openai_tts_combo.setCurrentText(CONFIG["openai_tts_voice"])
        
        # Load OpenAI TTS speed setting
        speed_value = CONFIG.get("openai_tts_speed", 1.0)
        self.openai_tts_speed_slider.setValue(int(speed_value * 100))
        self.update_speed_label()  # Update the label to show current value
''', '', p)
s = rep(s, '''        CONFIG["openai_tts_voice"] = self.openai_tts_combo.currentText()
        CONFIG["openai_tts_speed"] = self.openai_tts_speed_slider.value() / 100.0
''', '', p)
s = rep(s, '''    def update_speed_label(self):
        """Update the speed label when the slider value changes"""
        speed_value = self.openai_tts_speed_slider.value() / 100.0
        self.openai_tts_speed_label.setText(f"{speed_value:.1f}x")

''', '', p)
s = rep(s, '            self.panel_openai_tts.setVisible(False)\n', '', p)
s = rep(s, '            self.panel_openai_tts.setVisible(engine == "OpenAI TTS")\n', '', p)
s = rep(s, '''    def validate_openai_key(self):
        # Simple check for OpenAI key validity
        key = self.openai_key.text().strip()
        if not key:
            QMessageBox.warning(self, "Missing Key", "Please enter your OpenAI API key.")
            return
        try:
            if key.startswith("sk-ant-"):  # Claude key
                h = {"x-api-key": key, "anthropic-version": "2023-06-01"}
                r = requests.get("https://api.anthropic.com/v1/models", headers=h, timeout=10)
                r.raise_for_status()
                QMessageBox.information(self, "Key Valid", "Claude API key is valid.")
                return
            h = {"Authorization": f"Bearer {key}"}
            r = requests.get("https://api.openai.com/v1/models", headers=h, timeout=10)
            r.raise_for_status()
            QMessageBox.information(self, "Key Valid", "OpenAI API key is valid.")''', '''    def validate_api_key(self):
        key = self.api_key.text().strip()
        if not key:
            QMessageBox.warning(self, "Missing Key", "Please enter your Claude API key.")
            return
        try:
            h = {"x-api-key": key, "anthropic-version": "2023-06-01"}
            r = requests.get("https://api.anthropic.com/v1/models", headers=h, timeout=10)
            r.raise_for_status()
            QMessageBox.information(self, "Key Valid", "Claude API key is valid.")''', p)
s = s.replace("self.openai_key", "self.api_key").replace("self.validate_openai_key", "self.validate_api_key")
s = s.replace("self.gpt_prompt_input", "self.prompt_input")
s = s.replace('CONFIG["openai_key"]', 'CONFIG["api_key"]').replace('CONFIG["openai_model"]', 'CONFIG["model"]').replace('CONFIG["gpt_prompt"]', 'CONFIG["prompt"]')
save(p, s)

# ---- everything else ----
specific = [
    ('"No OpenAI API key set. Please set your API key in the settings."', '"No Claude API key set. Please set your API key in the settings."'),
    ('"Sending request to OpenAI..."', '"Sending request to Claude..."'),
    ('"Received explanation from OpenAI"', '"Received explanation from Claude"'),
    ('"Generating explanation with OpenAI..."', '"Generating explanation with Claude..."'),
    ('''        if "OpenAI TTS" in all_errors_text:
            hints.add("💡 OpenAI TTS error detected: Check your OpenAI API key and that your account supports text-to-speech.")
''', ''),
    ("(e.g., 'gpt-4', 'gpt-3.5-turbo')", "(e.g., 'claude-haiku-5-5', 'claude-sonnet-5-5')"),
    ('"Please set your OpenAI API key in the AI Language Explainer Settings."', '"Please set your Claude API key in the AI Language Explainer Settings."'),
    ("        # Check for OpenAI TTS errors\n", ""),
    ('"Sending request to OpenAI"', '"Sending request to Claude"'),
    ("# Process with OpenAI (only if text generation is needed)", "# Generate the explanation with Claude (only if text generation is needed)"),
    ('"Text generation needed - preparing prompt for OpenAI"', '"Text generation needed - preparing prompt for Claude"'),
]
generic = [
    ('CONFIG["openai_key"]', 'CONFIG["api_key"]'), ('CONFIG.get("openai_key"', 'CONFIG.get("api_key"'),
    ("CONFIG.get('openai_key'", "CONFIG.get('api_key'"), ("CONFIG['openai_key']", "CONFIG['api_key']"),
    ('CONFIG["openai_model"]', 'CONFIG["model"]'), ("CONFIG['openai_model']", "CONFIG['model']"),
    ('CONFIG["gpt_prompt"]', 'CONFIG["prompt"]'), ("CONFIG['gpt_prompt']", "CONFIG['prompt']"),
    ("process_with_openai", "generate_explanation"),
    ("gpt_explanation", "alx_generate_explanation"), ("gpt-button", "alx-button"),
]
for f in glob.glob("**/*.py", recursive=True):
    if f in ("alx/config.py",) or "__pycache__" in f:
        continue
    s = load(f); o = s
    for a, b in specific + generic:
        s = s.replace(a, b)
    if s != o:
        save(f, s)

left = []
for f in glob.glob("**/*.py", recursive=True):
    if f == "alx/config.py" or "__pycache__" in f:
        continue
    for i, line in enumerate(load(f).splitlines(), 1):
        if "openai" in line.lower() or "gpt" in line.lower():
            left.append(f"{f}:{i}: {line.strip()}")
print("leftover mentions:", left or "none")
