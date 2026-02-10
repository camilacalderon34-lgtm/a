# videopipe

Pipeline automatizado de generación de videos con IA.

Genera videos completos a partir de un tema: **guion → voiceover → video (Veo 3) → edición final**.

## Arquitectura

```
Topic (texto) ──→ Guion (LLM) ──→ Voiceover (TTS) ──→ Video clips (Veo 3) ──→ Edición (ffmpeg) ──→ Video final
```

### Pasos del pipeline

| Paso | Descripción | Proveedor |
|------|-------------|-----------|
| 1. Script | Genera un guion estructurado con escenas | Anthropic Claude / OpenAI GPT |
| 2. Voiceover | Genera audio narrado por escena | OpenAI TTS / ElevenLabs |
| 3. Video | Genera clips de video por escena | Google Veo 3 |
| 4. Edición | Sincroniza video+audio y concatena | ffmpeg |

## Instalación

```bash
# Clonar e instalar
pip install -e ".[dev]"

# Copiar configuración
cp .env.example .env
# Editar .env con tus API keys
```

### Dependencias del sistema

- Python >= 3.11
- ffmpeg y ffprobe en PATH

## Uso

### Generar un video completo

```bash
videopipe generate "La historia del café en 60 segundos"
```

### Con opciones

```bash
videopipe generate "5 tips para dormir mejor" --scenes 5 --verbose
```

### Preview del guion (sin costos de API de audio/video)

```bash
videopipe dry-run "Cómo funciona la inteligencia artificial"
```

### Reanudar un pipeline interrumpido

```bash
videopipe generate "" --resume output/<project-id>/project_state.json
```

### Ver estado de un proyecto

```bash
videopipe status output/<project-id>/project_state.json
```

## Configuración

Todas las opciones se configuran via variables de entorno o archivo `.env`. Ver `.env.example` para la lista completa.

### Proveedores soportados

**LLM (generación de guion):**
- `anthropic` - Claude (por defecto)
- `openai` - GPT-4o

**TTS (voiceover):**
- `openai` - OpenAI TTS (por defecto)
- `elevenlabs` - ElevenLabs

**Video:**
- Google Veo 3 (via API key o Vertex AI)

## Estructura del proyecto

```
src/videopipe/
├── cli.py                    # CLI (click)
├── config.py                 # Configuración desde .env
├── models.py                 # Modelos de datos (Pydantic)
├── pipeline.py               # Orquestador del pipeline
├── steps/
│   ├── script_gen.py         # Paso 1: Generación de guion
│   ├── voiceover.py          # Paso 2: Generación de audio
│   ├── video_gen.py          # Paso 3: Generación de video
│   └── video_edit.py         # Paso 4: Edición y composición
├── providers/
│   ├── llm/                  # Proveedores LLM
│   │   ├── anthropic_provider.py
│   │   └── openai_provider.py
│   ├── tts/                  # Proveedores TTS
│   │   ├── openai_tts.py
│   │   └── elevenlabs_tts.py
│   └── video/                # Proveedores de video
│       └── veo3_provider.py
└── utils/
    ├── ffmpeg.py             # Wrappers de ffmpeg
    └── files.py              # Utilidades de archivos
```

## Características

- **Reanudable**: Si el pipeline se interrumpe, puede continuar desde el último paso completado
- **Idempotente**: Los archivos ya generados no se regeneran
- **Modular**: Cada proveedor es independiente e intercambiable
- **Configurable**: Todo se configura via variables de entorno
