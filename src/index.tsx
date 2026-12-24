// VIOLA Capture per Steam Deck – pannello nel menu rapido («…»)
import { ButtonItem, PanelSection, PanelSectionRow, TextField, Field, ToggleField, ConfirmModal, showModal, staticClasses, Navigation } from "@decky/ui";
import { addEventListener, removeEventListener, callable, definePlugin, toaster } from "@decky/api";
import { useEffect, useState } from "react";
import { FaVideo } from "react-icons/fa";
import { t, msg, LINGUA } from "./i18n";

type Stato = { stato: string; messaggio: string; regia: string; codice: string; attivo: boolean; omt: boolean; omt_attivo: boolean; omt_info: string; cursore: boolean; fps: number };

const leggiStato = callable<[], Stato>("leggi_stato");
const collega = callable<[codice: string], boolean | string>("collega");
const rispondi = callable<[si: boolean], boolean>("rispondi");
const scollega = callable<[], boolean>("scollega");
const impostaOmt = callable<[acceso: boolean], boolean | string>("imposta_omt");
const impostaCursore = callable<[acceso: boolean], boolean | string>("imposta_cursore");
const impostaFps = callable<[fps: number], boolean>("imposta_fps");
const impostaLingua = callable<[lingua: string], boolean>("imposta_lingua");
const LOGO = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxNzAgMTcwIj4KPHJlY3Qgd2lkdGg9IjE3MCIgaGVpZ2h0PSIxNzAiIHJ4PSIzOCIgZmlsbD0iIzFDMEIzMyIvPgo8cmVjdCB4PSIxMCIgeT0iNTYiIHdpZHRoPSIxNTAiIGhlaWdodD0iNTgiIHJ4PSIyNiIgZmlsbD0iIzNCMjU2MCIvPgo8Y2lyY2xlIGN4PSIzMCIgY3k9Ijc0IiByPSI3IiBmaWxsPSIjNUI0Mzg1Ii8+PGNpcmNsZSBjeD0iMzAiIGN5PSI3NCIgcj0iMyIgZmlsbD0iIzJFMUE0RCIvPgo8Y2lyY2xlIGN4PSIxNDAiIGN5PSI5NiIgcj0iNyIgZmlsbD0iIzVCNDM4NSIvPjxjaXJjbGUgY3g9IjE0MCIgY3k9Ijk2IiByPSIzIiBmaWxsPSIjMkUxQTREIi8+CjxyZWN0IHg9IjI0IiB5PSI5MiIgd2lkdGg9IjEyIiBoZWlnaHQ9IjQiIHJ4PSIxIiBmaWxsPSIjNUI0Mzg1Ii8+PHJlY3QgeD0iMjgiIHk9Ijg4IiB3aWR0aD0iNCIgaGVpZ2h0PSIxMiIgcng9IjEiIGZpbGw9IiM1QjQzODUiLz4KPGNpcmNsZSBjeD0iMTM4IiBjeT0iNzAiIHI9IjIuNiIgZmlsbD0iIzVCNDM4NSIvPjxjaXJjbGUgY3g9IjE0NCIgY3k9Ijc1IiByPSIyLjYiIGZpbGw9IiM1QjQzODUiLz48Y2lyY2xlIGN4PSIxMzIiIGN5PSI3NSIgcj0iMi42IiBmaWxsPSIjNUI0Mzg1Ii8+PGNpcmNsZSBjeD0iMTM4IiBjeT0iODAiIHI9IjIuNiIgZmlsbD0iIzVCNDM4NSIvPgo8cmVjdCB4PSI1MCIgeT0iNjIiIHdpZHRoPSI3MCIgaGVpZ2h0PSI0NiIgcng9IjUiIGZpbGw9IiMxMjA3MjIiLz4KPGcgdHJhbnNmb3JtPSJ0cmFuc2xhdGUoODUgODcpIHNjYWxlKDAuMDg1KSI+PGVsbGlwc2UgY3g9IjAiIGN5PSItMTcwIiByeD0iMTUwIiByeT0iMjE1IiBmaWxsPSIjOEI1Q0Y2IiBvcGFjaXR5PSIwLjkyIi8+PGVsbGlwc2UgY3g9IjAiIGN5PSItMTcwIiByeD0iMTUwIiByeT0iMjE1IiBmaWxsPSIjQzRCNUZEIiBvcGFjaXR5PSIwLjg4IiB0cmFuc2Zvcm09InJvdGF0ZSgxMjApIi8+PGVsbGlwc2UgY3g9IjAiIGN5PSItMTcwIiByeD0iMTUwIiByeT0iMjE1IiBmaWxsPSIjNkQyOEQ5IiBvcGFjaXR5PSIwLjkyIiB0cmFuc2Zvcm09InJvdGF0ZSgyNDApIi8+PGNpcmNsZSByPSI4MCIgZmlsbD0iI0ZGRkZGRiIvPjxjaXJjbGUgcj0iNTQiIGZpbGw9IiNGNDNGNUUiLz48L2c+Cjwvc3ZnPgo=";
const SITO = "https://lorelive.org/viola/";
const avvisa = (r: boolean | string) => { if (typeof r === "string") toaster.toast({ title: "VIOLA Capture", body: msg(r) }); };

function chiediOmt() {
  showModal(
    <ConfirmModal
      strTitle={t("omt")}
      strDescription={t("omt_conferma")}
      strOKButtonText={t("attiva")}
      strCancelButtonText={t("annulla")}
      onOK={() => impostaOmt(true).then(avvisa)}
    />
  );
}

const esc = (x: string) => x.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" } as any)[c]);

function Pannello() {
  const [s, setS] = useState<Stato | null>(null);
  const [codice, setCodice] = useState("");
  const [inizio, setInizio] = useState(true);

  useEffect(() => {
    let vivo = true;
    const giro = async () => {
      try {
        const n = await leggiStato();
        if (!vivo) return;
        setS(n);
        if (inizio) { setCodice(n.codice || ""); setInizio(false); }
      } catch { /* backend non ancora pronto */ }
    };
    impostaLingua(LINGUA).catch(() => {});
    giro();
    const t = setInterval(giro, 1000);
    return () => { vivo = false; clearInterval(t); };
  }, [inizio]);

  const attivo = !!s?.attivo;
  return (
    <PanelSection>
      <PanelSectionRow>
        <Field label={t("stato")} description={msg(s?.messaggio || "")}>
          {t("st_" + (s?.stato || "fermo"))}
        </Field>
      </PanelSectionRow>

      {s?.stato === "consenso" && (
        <>
          <PanelSectionRow>
            <div style={{ fontSize: 13, lineHeight: 1.35 }} dangerouslySetInnerHTML={{ __html: t("richiesta", esc(s.regia)) }} />
          </PanelSectionRow>
          <PanelSectionRow>
            <ButtonItem layout="below" onClick={() => rispondi(true)}>{t("consenti")}</ButtonItem>
          </PanelSectionRow>
          <PanelSectionRow>
            <ButtonItem layout="below" onClick={() => rispondi(false)}>{t("rifiuta")}</ButtonItem>
          </PanelSectionRow>
        </>
      )}

      {!attivo && (
        <PanelSectionRow>
          <TextField label={t("codice")} value={codice}
            onChange={(e) => setCodice(e.target.value.toUpperCase())} />
        </PanelSectionRow>
      )}
      <PanelSectionRow>
        {attivo
          ? <ButtonItem layout="below" onClick={() => scollega()}>{t("scollega")}</ButtonItem>
          : <ButtonItem layout="below" disabled={codice.trim().length < 6} onClick={() => collega(codice).then(avvisa)}>{t("collega")}</ButtonItem>}
      </PanelSectionRow>
      <PanelSectionRow>
        <ToggleField
          label={t("omt")}
          description={s?.omt ? (msg(s.omt_info) || (s.omt_attivo ? t("omt_attivo") : t("omt_avvio"))) : t("omt_desc")}
          checked={!!s?.omt}
          onChange={(v) => (v ? chiediOmt() : impostaOmt(false))}
        />
      </PanelSectionRow>
      <PanelSectionRow>
        <ToggleField
          label={t("fps60")}
          description={s?.fps === 60 ? t("fps60_si") : t("fps60_no")}
          checked={s?.fps === 60}
          onChange={(v) => impostaFps(v ? 60 : 30)}
        />
      </PanelSectionRow>
      <PanelSectionRow>
        <ToggleField
          label={t("cursore")}
          description={t("cursore_desc")}
          checked={!!s?.cursore}
          onChange={(v) => impostaCursore(v).then(avvisa)}
        />
      </PanelSectionRow>
      <PanelSectionRow>
        <div style={{ display: "flex", gap: 10, alignItems: "center", marginTop: 6 }}>
          <img src={LOGO} width={40} height={40} style={{ borderRadius: 9, flex: "none" }} />
          <div style={{ fontSize: 12, lineHeight: 1.35 }} dangerouslySetInnerHTML={{ __html: t("viola") }} />
        </div>
      </PanelSectionRow>
      <PanelSectionRow>
        <ButtonItem layout="below" onClick={() => Navigation.NavigateToExternalWeb(SITO)}>{t("scopri")}</ButtonItem>
      </PanelSectionRow>
      <PanelSectionRow>
        <div style={{ fontSize: 11, opacity: 0.7, lineHeight: 1.3 }}>
          {t("nota")}
        </div>
      </PanelSectionRow>
    </PanelSection>
  );
}

export default definePlugin(() => {
  const ascolto = addEventListener<[regia: string]>("consenso", (regia) => {
    toaster.toast({ title: "VIOLA Capture", body: t("avviso_consenso", regia) });
  });
  return {
    name: "VIOLA Capture",
    titleView: <div className={staticClasses.Title}>VIOLA Capture</div>,
    content: <Pannello />,
    icon: <FaVideo />,
    onDismount() { removeEventListener("consenso", ascolto); },
  };
});
