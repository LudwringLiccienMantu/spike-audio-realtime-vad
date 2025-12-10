# Instalaciones del Sistema

Este documento lista todos los paquetes del sistema operativo (no Python) que deben instalarse para que la aplicación funcione correctamente.

## Ubuntu/Debian (WSL incluido)

### Dependencias de Audio (PulseAudio)

```bash
sudo apt update
sudo apt install -y pulseaudio-utils
```

- **pulseaudio-utils**: Proporciona `parec` para captura de audio en Linux/WSL

### Dependencias de Flet Desktop

```bash
sudo apt install -y libmpv2 libmpv-dev
sudo apt install -y gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-plugins-bad gstreamer1.0-plugins-ugly
```

- **libmpv2, libmpv-dev**: Reproductor de medios requerido por Flet
- **gstreamer1.0-plugins-***: Plugins de GStreamer para procesamiento multimedia

### Crear symlink para libmpv (si es necesario)

```bash
sudo ln -sf /usr/lib/x86_64-linux-gnu/libmpv.so.2 /usr/lib/x86_64-linux-gnu/libmpv.so.1
```

### Síntesis de Voz (para pruebas de audio)

```bash
sudo apt install -y espeak
```

- **espeak**: Motor de síntesis de voz para probar captura de audio del sistema

### Dependencias de PortAudio (para PyAudio)

```bash
sudo apt install -y portaudio19-dev
```

- **portaudio19-dev**: Requerido para compilar PyAudio

## Instalación Completa (Una línea)

```bash
sudo apt update && sudo apt install -y \
    pulseaudio-utils \
    libmpv2 \
    libmpv-dev \
    gstreamer1.0-plugins-base \
    gstreamer1.0-plugins-good \
    gstreamer1.0-plugins-bad \
    gstreamer1.0-plugins-ugly \
    espeak \
    portaudio19-dev
```

## Verificar Instalaciones

```bash
# Verificar parec
which parec

# Verificar libmpv
ls -la /usr/lib/x86_64-linux-gnu/libmpv*

# Verificar espeak
espeak --version

# Verificar dispositivos de audio en PulseAudio
pactl list sources short
```

## Notas para WSL

En WSL con WSLg, los dispositivos de audio típicos son:
- **RDPSource**: Micrófono (entrada desde Windows)
- **RDPSink.monitor**: Audio del sistema WSL (loopback)

> ⚠️ **Importante**: El audio capturado como "Audio del Sistema" en WSL solo incluye sonidos de aplicaciones Linux/WSL, NO el audio de Windows. Para capturar audio de Windows, usa la versión web (`http://localhost:8000`) en un navegador de Windows.
