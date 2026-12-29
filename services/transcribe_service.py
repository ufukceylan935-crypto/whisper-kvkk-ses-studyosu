import os

IMAGEIO_FFMPEG = None


def _get_ffmpeg_exe():
    global IMAGEIO_FFMPEG
    if IMAGEIO_FFMPEG is None:
        try:
            import imageio_ffmpeg
            IMAGEIO_FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            IMAGEIO_FFMPEG = "ffmpeg"
    return IMAGEIO_FFMPEG


def convert_to_wav(input_path, output_path, sample_rate=16000, channels=1):
    import av
    import wave

    container = av.open(input_path)
    try:
        audio_stream = next((s for s in container.streams if s.type == "audio"), None)
        if audio_stream is None:
            raise ValueError("Dosyada ses akışı bulunamadı")

        resampler = av.audio.resampler.AudioResampler(
            format="s16",
            layout="mono" if channels == 1 else "stereo",
            rate=sample_rate,
        )

        pcm_chunks = []
        for frame in container.decode(audio_stream):
            for out_frame in resampler.resample(frame):
                pcm_chunks.append(bytes(out_frame.planes[0]))
    finally:
        container.close()

    if not pcm_chunks:
        raise ValueError("Ses çerçevesi çözümlenemedi")

    pcm_data = b"".join(pcm_chunks)
    with wave.open(output_path, "wb") as wf:
        wf.setnchannels(1 if channels == 1 else 2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_data)
    return output_path


def transcribe_file(file_path, model="small", language="tr"):
    from faster_whisper import WhisperModel

    wav_path = file_path
    if not file_path.lower().endswith(".wav"):
        wav_path = file_path.rsplit(".", 1)[0] + "_conv.wav"
        convert_to_wav(file_path, wav_path)

    compute_type = "int8"
    model_size = "base" if model == "base" else "small"

    whisper_model = WhisperModel(model_size, device="cpu", compute_type=compute_type)

    segments_iter, info = whisper_model.transcribe(
        wav_path,
        language=language,
        beam_size=5,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500),
        word_timestamps=True,
        condition_on_previous_text=False,
        no_speech_threshold=0.6,
        initial_prompt="Türkçe konuşma, T.C. kimlik numarası.",
    )

    segments = []
    full_text_parts = []
    duration = 0.0

    for seg in segments_iter:
        words = []
        if hasattr(seg, "words") and seg.words:
            for w in seg.words:
                words.append({
                    "word": w.word,
                    "start": round(w.start, 2),
                    "end": round(w.end, 2),
                })
        segments.append({
            "start": round(seg.start, 2),
            "end": round(seg.end, 2),
            "text": seg.text.strip(),
            "words": words,
        })
        full_text_parts.append(seg.text.strip())
        duration = max(duration, seg.end)

    if wav_path != file_path and os.path.exists(wav_path):
        try:
            os.remove(wav_path)
        except OSError:
            pass

    return {
        "full_text": " ".join(full_text_parts).strip(),
        "segments": segments,
        "duration": round(duration, 2),
        "language": info.language,
    }
