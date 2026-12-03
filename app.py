"""Interface da aplicação (Streamlit).

Executar:  streamlit run app.py
"""
from __future__ import annotations

import tempfile
import time
from pathlib import Path

import altair as alt
import cv2
import pandas as pd
import streamlit as st

from src.acquisition.sources import FrameSource, InputError, load_image
from src.analyzer import Analyzer, AnalyzerConfig
from src.config import DATA_SAMPLES_DIR, IMAGE_EXTENSIONS, VIDEO_EXTENSIONS
from src.models.movements import MOVEMENTS, SIDES
from src.models.pose_estimator import ModelError
from src.preprocessing.pipeline import PreprocessConfig
from src.storage.sessions import load_sessions, save_session, side_comparison, validate_code

st.set_page_config(page_title="Goniômetro Digital", page_icon="🩺", layout="wide")

DISPLAY_MAX_HEIGHT = 400   # altura máxima do vídeo na tela, em pixels

st.markdown("""
<style>
.block-container {padding-top: 1.2rem; max-width: 1200px;}
h1.app-title {font-size: 1.9rem; margin: 0; padding: 0;}
.live-card {background:#FFFFFF; border:1px solid #E3E8E4; border-radius:14px;
            padding:18px 20px; line-height:1.35;}
.live-card .label {font-size:.8rem; color:#6B7A80; text-transform:uppercase; letter-spacing:.06em;}
.live-card .value {font-size:2.6rem; font-weight:600; color:#24323A;}
.live-card .sub {font-size:.95rem; color:#4A5A60; margin-bottom:10px;}
.bar {height:8px; background:#E6EFEE; border-radius:4px; overflow:hidden; margin:6px 0 2px;}
.bar > div {height:100%; background:#2A9D8F;}
.hint {font-size:.85rem; color:#6B7A80;}
</style>""", unsafe_allow_html=True)


# --------------------------------------------------------------------------
# Barra lateral
# --------------------------------------------------------------------------
def sidebar():
    st.sidebar.header("Avaliação")
    patient = st.sidebar.text_input("Código do paciente", placeholder="ex.: P001",
                                    help="Use um código, nunca o nome do paciente.")
    movement = st.sidebar.selectbox("Movimento", list(MOVEMENTS))
    spec = MOVEMENTS[movement]
    side = st.sidebar.radio("Lado", list(SIDES), horizontal=True)
    st.sidebar.caption(f"📷 {spec.camera}")
    st.sidebar.caption(f"Referência: 0–{spec.reference:.0f}° (Marques, 2003)")

    st.sidebar.header("Entrada")
    source = st.sidebar.radio("Fonte", ["Webcam", "Enviar vídeo", "Enviar imagem",
                                        "Vídeo de exemplo"])
    payload, camera_index = None, 0
    if source == "Vídeo de exemplo":
        samples = sorted(p for p in DATA_SAMPLES_DIR.glob("*")
                         if p.suffix.lower() in VIDEO_EXTENSIONS)
        if samples:
            payload = st.sidebar.selectbox("Arquivo", samples, format_func=lambda p: p.name)
        else:
            st.sidebar.info("Coloque vídeos na pasta data_samples/ para usá-los aqui.")
    elif source == "Enviar vídeo":
        payload = st.sidebar.file_uploader("Vídeo", type=[e.strip(".") for e in VIDEO_EXTENSIONS])
    elif source == "Enviar imagem":
        payload = st.sidebar.file_uploader("Imagem", type=[e.strip(".") for e in IMAGE_EXTENSIONS])
    else:
        camera_index = st.sidebar.number_input("Índice da câmera", 0, 5, 0)

    with st.sidebar.expander("Ajustes da medição"):
        start = st.slider("Início de uma tentativa (graus)", 5, 60, 20, 5,
                          help="A tentativa começa quando a amplitude passa deste valor "
                               "e termina quando volta abaixo da metade dele.")
        variant = st.radio("Modelo de pose", ["lite", "full"], horizontal=True,
                           help="lite é mais rápido; full é mais preciso.")
        min_conf = st.slider("Confiança mínima de detecção", 0.1, 0.9, 0.5, 0.05)
        min_vis = st.slider("Visibilidade mínima dos pontos", 0.1, 0.9, 0.5, 0.05)
        alpha = st.slider("Suavização (alfa da EMA)", 0.1, 1.0, 0.5, 0.05,
                          help="1 = sem suavização. Menor = mais estável, com mais atraso.")

    with st.sidebar.expander("Pré-processamento"):
        max_side = st.select_slider("Resolução de processamento", [320, 480, 640, 800, 960],
                                    value=640)
        use_clahe = st.checkbox("Equalização de brilho (CLAHE)", True)
        clip = st.slider("Intensidade do CLAHE", 1.0, 5.0, 2.0, 0.5, disabled=not use_clahe)
        blur = st.select_slider("Suavização Gaussiana (kernel)", [0, 3, 5, 7], value=0)
        mirror = st.checkbox("Espelhar imagem", value=(source == "Webcam"))
        rx = st.slider("Região de interesse: horizontal (%)", 0, 100, (0, 100), 5)
        ry = st.slider("Região de interesse: vertical (%)", 0, 100, (0, 100), 5)

    with st.sidebar.expander("Visualização"):
        comparison = st.checkbox("Comparar original × processada × resultado")
        trail = st.slider("Trajetória (quadros)", 0, 90, 30, 5)
        save_video = st.checkbox("Gerar vídeo anotado para download")

    cfg = AnalyzerConfig(
        movement=movement, side=side, start_threshold=start, min_detection_conf=min_conf,
        min_visibility=min_vis, smoothing_alpha=alpha, model_variant=variant,
        comparison_view=comparison, trail_length=trail,
        preprocess=PreprocessConfig(max_side=max_side, mirror=mirror, use_clahe=use_clahe,
                                    clahe_clip=clip, blur_kernel=blur,
                                    roi=(rx[0] / 100, ry[0] / 100, rx[1] / 100, ry[1] / 100)))
    return patient, source, payload, int(camera_index), cfg, save_video


# --------------------------------------------------------------------------
# Exibição
# --------------------------------------------------------------------------
def show(slot, bgr):
    """Mostra a imagem limitando a altura, para caber na tela sem rolar."""
    h, w = bgr.shape[:2]
    scale = min(1.0, DISPLAY_MAX_HEIGHT / h)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    slot.image(rgb, width=int(w * scale))


def live_card(slot, analyzer: Analyzer, rom: float | None):
    spec, tracker = analyzer.spec, analyzer.tracker
    best = tracker.session_max
    pct = min(100.0, 100 * best / spec.reference)
    current = f"{rom:.0f}°" if rom is not None else "—"
    side = analyzer.main_side or "—"
    slot.markdown(f"""
<div class="live-card">
  <div class="label">Amplitude atual</div>
  <div class="value">{current}</div>
  <div class="sub">{spec.name} · lado {side.lower()}</div>
  <div class="label">Maior amplitude da sessão</div>
  <div class="value" style="font-size:1.8rem">{best:.0f}°</div>
  <div class="bar"><div style="width:{pct:.0f}%"></div></div>
  <div class="hint">{pct:.0f}% da referência de {spec.reference:.0f}°</div>
  <div class="sub" style="margin-top:10px">Tentativas concluídas: <b>{tracker.attempts}</b></div>
</div>""", unsafe_allow_html=True)


def summarize(analyzer: Analyzer) -> dict:
    tr = analyzer.tracker
    return {"movement": analyzer.spec.name, "reference": analyzer.spec.reference,
            "side": analyzer.main_side, "best": tr.best_peak(), "peaks": list(tr.peaks),
            "durations": list(tr.durations), "detection_rate": analyzer.detection_rate,
            "perf": analyzer.meter.summary(), "history": list(analyzer.history)}


def run_stream(source: FrameSource, cfg: AnalyzerConfig, frame_slot, card_slot, save_video):
    analyzer = Analyzer(cfg, video=True)
    writer, video_path = None, None
    start = time.monotonic()
    try:
        for index, frame in source.frames():
            ts = (int((time.monotonic() - start) * 1000) if source.is_camera
                  else int(index * 1000 / source.info.fps))
            result = analyzer.process(frame, ts)
            show(frame_slot, result.image)
            if index % 3 == 0:
                live_card(card_slot, analyzer, result.rom)
            if save_video:
                if writer is None:
                    video_path = Path(tempfile.gettempdir()) / "medicao_anotada.mp4"
                    h, w = result.image.shape[:2]
                    writer = cv2.VideoWriter(str(video_path), cv2.VideoWriter_fourcc(*"mp4v"),
                                             source.info.fps, (w, h))
                writer.write(result.image)
            if index % 15 == 0:
                st.session_state["last_run"] = summarize(analyzer)
    finally:
        if writer is not None:
            writer.release()
            st.session_state["video_path"] = str(video_path)
        st.session_state["last_run"] = summarize(analyzer)
        analyzer.close()
    if not analyzer.history:
        raise InputError("Nenhum quadro foi processado.")


# --------------------------------------------------------------------------
# Resumo e ficha
# --------------------------------------------------------------------------
def show_summary(summary: dict, patient: str):
    st.divider()
    st.subheader("Resultado da medição")
    ref = summary["reference"]
    pct = 100 * summary["best"] / ref if ref else 0
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Maior amplitude", f"{summary['best']:.0f}°")
    c2.metric("Referência (Marques, 2003)", f"0–{ref:.0f}°")
    c3.metric("Em relação à referência", f"{pct:.0f}%")
    c4.metric("Tentativas", len(summary["peaks"]))

    if summary["detection_rate"] == 0:
        st.warning("Ninguém foi detectado. Melhore a iluminação, mostre o membro inteiro "
                   "ou reduza a confiança mínima em Ajustes da medição.")
        return

    history = pd.DataFrame(summary["history"])
    left, right = st.columns([3, 2])
    with left:
        st.markdown("**Amplitude ao longo do tempo**")
        if history["amplitude"].notna().any():
            chart = history.set_index("tempo_s")[["amplitude"]].copy()
            chart["referência"] = ref
            st.line_chart(chart, color=["#2A9D8F", "#E9C46A"], height=240)
    with right:
        if summary["peaks"]:
            st.markdown("**Cada tentativa**")
            n = len(summary["peaks"])
            durations = summary["durations"] + [None] * (n - len(summary["durations"]))
            st.dataframe(pd.DataFrame({
                "tentativa": range(1, n + 1),
                "pico (°)": [round(p, 1) for p in summary["peaks"]],
                "duração (s)": [None if d is None else round(d, 1) for d in durations],
            }), hide_index=True, height=240)
        else:
            st.info("Nenhuma tentativa completa: o movimento não passou do limiar de início "
                    "e voltou. A maior amplitude acima continua válida.")

    perf = summary["perf"]
    st.caption(f"Pessoa detectada em {summary['detection_rate']:.0%} dos quadros · "
               f"{perf.get('fps_medio', 0):.1f} FPS de processamento · "
               f"{perf.get('total_ms', 0):.1f} ms por quadro")

    st.markdown("**Salvar na ficha do paciente**")
    col_obs, col_btn = st.columns([3, 1])
    note = col_obs.text_input("Observação (opcional)", placeholder="ex.: após 4 sessões, dor leve no fim",
                              label_visibility="collapsed")
    if col_btn.button("💾 Salvar", width="stretch"):
        try:
            save_session({"paciente": patient, "movimento": summary["movement"],
                          "lado": summary["side"] or "", "amplitude_max": round(summary["best"], 1),
                          "referencia": ref, "percentual_referencia": round(pct, 1),
                          "tentativas": len(summary["peaks"]), "observacao": note})
            st.success("Sessão salva. Veja a aba Evolução do paciente.")
        except ValueError as exc:
            st.error(str(exc))

    d1, d2 = st.columns(2)
    d1.download_button("Baixar dados por quadro (CSV)", history.to_csv(index=False),
                       file_name="medicao_quadros.csv", mime="text/csv")
    video_path = st.session_state.get("video_path")
    if video_path and Path(video_path).exists():
        d2.download_button("Baixar vídeo anotado (MP4)", Path(video_path).read_bytes(),
                           file_name="medicao_anotada.mp4", mime="video/mp4")


def evolution_tab(patient: str):
    try:
        df = load_sessions()
    except ValueError as exc:
        st.error(str(exc))
        return
    if df.empty:
        st.info("Ainda não há sessões salvas. Faça uma medição e clique em Salvar.")
        return
    patients = sorted(df["paciente"].unique())
    try:
        default = patients.index(validate_code(patient)) if patient else 0
    except ValueError:
        default = 0
    chosen = st.selectbox("Paciente", patients, index=default)
    sub = df[df["paciente"] == chosen]
    for movement, group in sub.groupby("movimento"):
        st.markdown(f"**{movement}** · referência 0–{group['referencia'].iloc[-1]:.0f}°")
        ref = float(group["referencia"].iloc[-1])
        line = alt.Chart(group).mark_line(point=alt.OverlayMarkDef(size=70)).encode(
            x=alt.X("data:T", title="sessão", axis=alt.Axis(format="%d/%m")),
            y=alt.Y("amplitude_max:Q", title="amplitude máxima (°)",
                    scale=alt.Scale(domain=[0, max(ref, group["amplitude_max"].max()) + 10])),
            color=alt.Color("lado:N", scale=alt.Scale(domain=["Esquerdo", "Direito"],
                                                      range=["#E9A06A", "#2A9D8F"])),
            tooltip=["data:T", "lado", "amplitude_max", "observacao"])
        rule = alt.Chart(pd.DataFrame({"y": [ref]})).mark_rule(
            strokeDash=[6, 4], color="#B8C4C2").encode(y="y:Q")
        st.altair_chart(rule + line, width="stretch")
        st.caption("Linha tracejada: referência de Marques (2003).")
    comparison = side_comparison(df, chosen)
    if not comparison.empty:
        st.markdown("**Lado esquerdo × direito (última medição de cada lado)**")
        st.dataframe(comparison)
    with st.expander("Todas as sessões deste paciente"):
        st.dataframe(sub.sort_values("data", ascending=False), hide_index=True)


# --------------------------------------------------------------------------
def main():
    st.markdown('<h1 class="app-title">🩺 Goniômetro Digital</h1>', unsafe_allow_html=True)
    st.caption("Medição da amplitude de movimento articular por visão computacional. "
               "Ferramenta de apoio ao fisioterapeuta: não substitui a avaliação "
               "profissional nem um goniômetro validado.")

    patient, source_type, payload, cam_index, cfg, save_video = sidebar()
    tab_measure, tab_evolution = st.tabs(["Medição", "Evolução do paciente"])

    with tab_measure:
        b1, b2, _ = st.columns([1, 1, 4])
        run = b1.button("▶ Medir", type="primary", width="stretch")
        # "Parar" reexecuta o script, o que interrompe o laço de quadros.
        b2.button("■ Parar", width="stretch")
        col_video, col_card = st.columns([3, 1.3])
        frame_slot = col_video.empty()
        card_slot = col_card.empty()

        if run:
            for key in ("last_run", "video_path"):
                st.session_state.pop(key, None)
            tmp_path = None
            try:
                if source_type == "Enviar imagem":
                    if payload is None:
                        raise InputError("Envie uma imagem antes de medir.")
                    image = load_image(payload.getvalue())
                    analyzer = Analyzer(cfg, video=False)
                    try:
                        result = analyzer.process(image)
                        show(frame_slot, result.image)
                        live_card(card_slot, analyzer, result.rom)
                        st.session_state["last_run"] = summarize(analyzer)
                    finally:
                        analyzer.close()
                else:
                    if source_type == "Webcam":
                        source = FrameSource.from_camera(cam_index)
                    elif source_type == "Vídeo de exemplo":
                        if payload is None:
                            raise InputError("Nenhum vídeo de exemplo disponível em data_samples/.")
                        source = FrameSource.from_video(payload)
                    else:
                        if payload is None:
                            raise InputError("Envie um vídeo antes de medir.")
                        with tempfile.NamedTemporaryFile(delete=False,
                                                         suffix=Path(payload.name).suffix) as tmp:
                            tmp.write(payload.getvalue())
                            tmp_path = Path(tmp.name)
                        source = FrameSource.from_video(tmp_path)
                    run_stream(source, cfg, frame_slot, card_slot, save_video)
            except (InputError, ModelError, ValueError) as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Erro inesperado: {exc}")
            finally:
                if tmp_path is not None:
                    tmp_path.unlink(missing_ok=True)
        elif "last_run" not in st.session_state:
            frame_slot.info("Escolha o movimento e a fonte na barra lateral e clique em **▶ Medir**.")

        if "last_run" in st.session_state:
            show_summary(st.session_state["last_run"], patient)

    with tab_evolution:
        evolution_tab(patient)


if __name__ == "__main__":
    main()
