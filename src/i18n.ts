// Testi del pannello nelle 6 lingue di VIOLA. Lingua: quella dell'interfaccia di Steam, altrimenti inglese.
export type Lingua = "it" | "en" | "es" | "pt" | "fr" | "de";

const STEAM: Record<string, Lingua> = {
  italian: "it", english: "en", spanish: "es", latam: "es", portuguese: "pt", brazilian: "pt",
  french: "fr", german: "de",
};

export function lingua(): Lingua {
  try {
    const w = window as any;
    const s: string | undefined = w.LocalizationManager?.m_rgLocalesToUse?.[0];
    if (s && STEAM[s]) return STEAM[s];
    const n = (navigator.language || "en").slice(0, 2).toLowerCase();
    if (["it", "en", "es", "pt", "fr", "de"].includes(n)) return n as Lingua;
  } catch { /* lingua non leggibile */ }
  return "en";
}

type Testi = Record<string, string>;

const en: Testi = {
  st_fermo: "Not connected", st_preparazione: "Preparing…", st_avvio: "Starting…", st_consenso: "Request from the director",
  st_attesa: "Waiting", st_collegato: "Connected", "st_in-onda": "● On air", st_errore: "Error",
  stato: "Status", codice: "Director code", collega: "Connect", scollega: "Disconnect", consenti: "Allow", rifiuta: "Decline",
  richiesta: "The director <b>“{0}”</b> wants to see your game and hear its audio. If you weren't expecting this connection, press Decline.",
  omt: "Local network (OMT)", omt_desc: "For VIOLA, OBS and other apps on the same network. One at a time with the code connection.",
  omt_attivo: "● OMT active", omt_conferma: "Your game and its audio will be visible to every OMT app on your network (VIOLA, OBS, vMix…), without a code. It uses more CPU while you play. If the code connection is active, it will be closed. Turn it on?",
  attiva: "Turn on", annulla: "Cancel",
  fps60: "60 frames per second", fps60_si: "Smoother, uses more bandwidth (applies immediately)", fps60_no: "30 frames per second (applies immediately)",
  cursore: "Show mouse cursor", cursore_desc: "Draws the pointer on the image you send (hides when idle)",
  viola: "<b>VIOLA</b> is the live video mixer by Lorelive for Windows and Mac: multicam switching, streaming, recording and remote guests.",
  scopri: "Discover VIOLA · lorelive.org/viola",
  nota: "Get the code from whoever runs the VIOLA production. Video and audio go straight to their computer.",
  avviso_consenso: "“{0}” wants to see your game: open the ••• menu to answer.",
  codice_non_valido: "Invalid code: ask the director for it (6–24 letters, digits or hyphens).",
  attesa_regia: "Waiting for the director to accept…", flatpak_mancante: "Flatpak not found on this system.",
  primo_avvio: "First start: downloading the video components (a few hundred MB)…",
  download_fallito: "Could not download the video components: check your connection and try again.",
  collegamento_server: "Connecting to the server…", chiuso_generico: "VIOLA Capture stopped. Try again or check the code.",
  chiede_gioco: "“{0}” wants to see your game.", collegato: "Connected to the director.", in_onda: "On air: the director sees your game.",
  collegato_non_onda: "Connected to the director (not on air).",
  regia_assente: "The director is not open or the code is not active: retrying…",
  regia_chiusa: "The director closed VIOLA: waiting for it to come back.",
  av_codice_chiuso: "Connection to the director closed: only one output at a time.",
  av_omt_spento: "Local network (OMT) turned off: only one output at a time.",
  omt_avvio: "Starting…", omt_fermo: "OMT stopped (code {0}).", omt_collegati: "connected: {0}",
};

const it: Testi = {
  st_fermo: "Non collegato", st_preparazione: "Preparazione…", st_avvio: "Avvio…", st_consenso: "Richiesta della regia",
  st_attesa: "In attesa", st_collegato: "Collegato", "st_in-onda": "● In onda", st_errore: "Errore",
  stato: "Stato", codice: "Codice della regia", collega: "Collegati", scollega: "Scollega", consenti: "Consenti", rifiuta: "Rifiuta",
  richiesta: "La regia <b>«{0}»</b> chiede di vedere il gioco e sentire l'audio. Se non aspettavi questo collegamento, premi Rifiuta.",
  omt: "Rete locale (OMT)", omt_desc: "Per VIOLA, OBS e altri programmi sulla stessa rete. Uno alla volta con il collegamento a codice.",
  omt_attivo: "● OMT attivo", omt_conferma: "Il gioco e il suo audio saranno visibili a tutti i programmi OMT della tua rete (VIOLA, OBS, vMix…), senza codice. Usa più processore mentre giochi. Se il collegamento a codice è attivo, verrà chiuso. Attivare?",
  attiva: "Attiva", annulla: "Annulla",
  fps60: "60 fotogrammi al secondo", fps60_si: "Più fluido, usa più rete (vale subito)", fps60_no: "30 fotogrammi al secondo (vale subito)",
  cursore: "Mostra il cursore del mouse", cursore_desc: "Disegna il puntatore nell'immagine inviata (si nasconde se resta fermo)",
  viola: "<b>VIOLA</b> è il mixer video dal vivo di Lorelive per Windows e Mac: regia multicamera, dirette, registrazione e ospiti a distanza.",
  scopri: "Scopri VIOLA · lorelive.org/viola",
  nota: "Il codice te lo dà chi fa la regia in VIOLA. Immagine e audio vanno direttamente al suo computer.",
  avviso_consenso: "«{0}» chiede di vedere il gioco: apri il menu ••• per rispondere.",
  codice_non_valido: "Codice non valido: chiedilo alla regia (6–24 lettere, numeri o trattini).",
  attesa_regia: "In attesa che la regia accetti…", flatpak_mancante: "Flatpak non trovato su questo sistema.",
  primo_avvio: "Primo avvio: scarico i componenti video (alcune centinaia di MB)…",
  download_fallito: "Download dei componenti video non riuscito: controlla la connessione e riprova.",
  collegamento_server: "Collegamento al server…", chiuso_generico: "VIOLA Capture si è chiuso. Riprova o controlla il codice.",
  chiede_gioco: "«{0}» chiede di vedere il gioco.", collegato: "Collegato alla regia.", in_onda: "In onda: la regia vede il gioco.",
  collegato_non_onda: "Collegato alla regia (non in onda).",
  regia_assente: "La regia non è aperta o il codice non è attivo: riprovo…",
  regia_chiusa: "La regia ha chiuso VIOLA: aspetto che torni.",
  av_codice_chiuso: "Collegamento alla regia chiuso: si usa un invio per volta.",
  av_omt_spento: "Rete locale (OMT) spenta: si usa un invio per volta.",
  omt_avvio: "Avvio…", omt_fermo: "OMT si è fermato (codice {0}).", omt_collegati: "collegati: {0}",
};

const es: Testi = {
  st_fermo: "No conectado", st_preparazione: "Preparando…", st_avvio: "Iniciando…", st_consenso: "Solicitud de la realización",
  st_attesa: "En espera", st_collegato: "Conectado", "st_in-onda": "● En directo", st_errore: "Error",
  stato: "Estado", codice: "Código de la realización", collega: "Conectar", scollega: "Desconectar", consenti: "Permitir", rifiuta: "Rechazar",
  richiesta: "La realización <b>«{0}»</b> quiere ver tu juego y oír su audio. Si no esperabas esta conexión, pulsa Rechazar.",
  omt: "Red local (OMT)", omt_desc: "Para VIOLA, OBS y otras aplicaciones de la misma red. De uno en uno con la conexión por código.",
  omt_attivo: "● OMT activo", omt_conferma: "Tu juego y su audio serán visibles para todas las aplicaciones OMT de tu red (VIOLA, OBS, vMix…), sin código. Usa más procesador mientras juegas. Si la conexión por código está activa, se cerrará. ¿Activar?",
  attiva: "Activar", annulla: "Cancelar",
  fps60: "60 fotogramas por segundo", fps60_si: "Más fluido, usa más ancho de banda (se aplica al instante)", fps60_no: "30 fotogramas por segundo (se aplica al instante)",
  cursore: "Mostrar el cursor del ratón", cursore_desc: "Dibuja el puntero en la imagen enviada (se oculta si no se mueve)",
  viola: "<b>VIOLA</b> es el mezclador de vídeo en directo de Lorelive para Windows y Mac: realización multicámara, streaming, grabación e invitados a distancia.",
  scopri: "Descubre VIOLA · lorelive.org/viola",
  nota: "El código te lo da quien hace la realización en VIOLA. La imagen y el audio van directamente a su ordenador.",
  avviso_consenso: "«{0}» quiere ver tu juego: abre el menú ••• para responder.",
  codice_non_valido: "Código no válido: pídelo a la realización (6–24 letras, números o guiones).",
  attesa_regia: "Esperando a que la realización acepte…", flatpak_mancante: "Flatpak no encontrado en este sistema.",
  primo_avvio: "Primer inicio: descargando los componentes de vídeo (unos cientos de MB)…",
  download_fallito: "No se pudieron descargar los componentes de vídeo: comprueba la conexión y vuelve a intentarlo.",
  collegamento_server: "Conectando con el servidor…", chiuso_generico: "VIOLA Capture se ha cerrado. Vuelve a intentarlo o comprueba el código.",
  chiede_gioco: "«{0}» quiere ver tu juego.", collegato: "Conectado a la realización.", in_onda: "En directo: la realización ve tu juego.",
  collegato_non_onda: "Conectado a la realización (no en directo).",
  regia_assente: "La realización no está abierta o el código no está activo: reintentando…",
  regia_chiusa: "La realización cerró VIOLA: esperando a que vuelva.",
  av_codice_chiuso: "Conexión con la realización cerrada: una salida a la vez.",
  av_omt_spento: "Red local (OMT) desactivada: una salida a la vez.",
  omt_avvio: "Iniciando…", omt_fermo: "OMT se ha detenido (código {0}).", omt_collegati: "conectados: {0}",
};

const pt: Testi = {
  st_fermo: "Não conectado", st_preparazione: "Preparando…", st_avvio: "Iniciando…", st_consenso: "Pedido da produção",
  st_attesa: "Aguardando", st_collegato: "Conectado", "st_in-onda": "● Ao vivo", st_errore: "Erro",
  stato: "Estado", codice: "Código da produção", collega: "Conectar", scollega: "Desconectar", consenti: "Permitir", rifiuta: "Recusar",
  richiesta: "A produção <b>«{0}»</b> quer ver o seu jogo e ouvir o áudio. Se não esperava esta conexão, toque em Recusar.",
  omt: "Rede local (OMT)", omt_desc: "Para VIOLA, OBS e outros apps na mesma rede. Um de cada vez com a conexão por código.",
  omt_attivo: "● OMT ativo", omt_conferma: "O seu jogo e o áudio ficarão visíveis para todos os apps OMT da sua rede (VIOLA, OBS, vMix…), sem código. Usa mais processador enquanto joga. Se a conexão por código estiver ativa, será fechada. Ativar?",
  attiva: "Ativar", annulla: "Cancelar",
  fps60: "60 quadros por segundo", fps60_si: "Mais fluido, usa mais banda (vale na hora)", fps60_no: "30 quadros por segundo (vale na hora)",
  cursore: "Mostrar o cursor do mouse", cursore_desc: "Desenha o ponteiro na imagem enviada (some quando parado)",
  viola: "<b>VIOLA</b> é o mixer de vídeo ao vivo da Lorelive para Windows e Mac: produção multicâmera, transmissões, gravação e convidados remotos.",
  scopri: "Conheça o VIOLA · lorelive.org/viola",
  nota: "O código é dado por quem faz a produção no VIOLA. Imagem e áudio vão direto para o computador dessa pessoa.",
  avviso_consenso: "«{0}» quer ver o seu jogo: abra o menu ••• para responder.",
  codice_non_valido: "Código inválido: peça-o à produção (6–24 letras, números ou hífens).",
  attesa_regia: "Aguardando a produção aceitar…", flatpak_mancante: "Flatpak não encontrado neste sistema.",
  primo_avvio: "Primeiro início: baixando os componentes de vídeo (algumas centenas de MB)…",
  download_fallito: "Não foi possível baixar os componentes de vídeo: verifique a conexão e tente de novo.",
  collegamento_server: "Conectando ao servidor…", chiuso_generico: "O VIOLA Capture foi encerrado. Tente de novo ou verifique o código.",
  chiede_gioco: "«{0}» quer ver o seu jogo.", collegato: "Conectado à produção.", in_onda: "Ao vivo: a produção vê o seu jogo.",
  collegato_non_onda: "Conectado à produção (não ao vivo).",
  regia_assente: "A produção não está aberta ou o código não está ativo: tentando de novo…",
  regia_chiusa: "A produção fechou o VIOLA: aguardando o retorno.",
  av_codice_chiuso: "Conexão com a produção encerrada: uma saída de cada vez.",
  av_omt_spento: "Rede local (OMT) desligada: uma saída de cada vez.",
  omt_avvio: "Iniciando…", omt_fermo: "O OMT parou (código {0}).", omt_collegati: "conectados: {0}",
};

const fr: Testi = {
  st_fermo: "Non connecté", st_preparazione: "Préparation…", st_avvio: "Démarrage…", st_consenso: "Demande de la régie",
  st_attesa: "En attente", st_collegato: "Connecté", "st_in-onda": "● À l'antenne", st_errore: "Erreur",
  stato: "État", codice: "Code de la régie", collega: "Se connecter", scollega: "Se déconnecter", consenti: "Autoriser", rifiuta: "Refuser",
  richiesta: "La régie <b>« {0} »</b> souhaite voir votre jeu et entendre son audio. Si vous n'attendiez pas cette connexion, appuyez sur Refuser.",
  omt: "Réseau local (OMT)", omt_desc: "Pour VIOLA, OBS et d'autres applications du même réseau. Un seul à la fois avec la connexion par code.",
  omt_attivo: "● OMT actif", omt_conferma: "Votre jeu et son audio seront visibles par toutes les applications OMT de votre réseau (VIOLA, OBS, vMix…), sans code. Cela utilise plus de processeur pendant que vous jouez. Si la connexion par code est active, elle sera fermée. Activer ?",
  attiva: "Activer", annulla: "Annuler",
  fps60: "60 images par seconde", fps60_si: "Plus fluide, utilise plus de bande passante (immédiat)", fps60_no: "30 images par seconde (immédiat)",
  cursore: "Afficher le curseur de la souris", cursore_desc: "Dessine le pointeur sur l'image envoyée (se masque à l'arrêt)",
  viola: "<b>VIOLA</b> est le mélangeur vidéo en direct de Lorelive pour Windows et Mac : réalisation multicaméra, streaming, enregistrement et invités à distance.",
  scopri: "Découvrir VIOLA · lorelive.org/viola",
  nota: "Le code vous est donné par la personne qui fait la régie dans VIOLA. L'image et l'audio vont directement sur son ordinateur.",
  avviso_consenso: "« {0} » souhaite voir votre jeu : ouvrez le menu ••• pour répondre.",
  codice_non_valido: "Code non valide : demandez-le à la régie (6 à 24 lettres, chiffres ou tirets).",
  attesa_regia: "En attente de l'acceptation de la régie…", flatpak_mancante: "Flatpak introuvable sur ce système.",
  primo_avvio: "Premier démarrage : téléchargement des composants vidéo (quelques centaines de Mo)…",
  download_fallito: "Échec du téléchargement des composants vidéo : vérifiez la connexion et réessayez.",
  collegamento_server: "Connexion au serveur…", chiuso_generico: "VIOLA Capture s'est arrêté. Réessayez ou vérifiez le code.",
  chiede_gioco: "« {0} » souhaite voir votre jeu.", collegato: "Connecté à la régie.", in_onda: "À l'antenne : la régie voit votre jeu.",
  collegato_non_onda: "Connecté à la régie (pas à l'antenne).",
  regia_assente: "La régie n'est pas ouverte ou le code n'est pas actif : nouvel essai…",
  regia_chiusa: "La régie a fermé VIOLA : en attente de son retour.",
  av_codice_chiuso: "Connexion à la régie fermée : une seule sortie à la fois.",
  av_omt_spento: "Réseau local (OMT) désactivé : une seule sortie à la fois.",
  omt_avvio: "Démarrage…", omt_fermo: "OMT s'est arrêté (code {0}).", omt_collegati: "connectés : {0}",
};

const de: Testi = {
  st_fermo: "Nicht verbunden", st_preparazione: "Vorbereitung…", st_avvio: "Start…", st_consenso: "Anfrage der Regie",
  st_attesa: "Warten", st_collegato: "Verbunden", "st_in-onda": "● Auf Sendung", st_errore: "Fehler",
  stato: "Status", codice: "Regie-Code", collega: "Verbinden", scollega: "Trennen", consenti: "Erlauben", rifiuta: "Ablehnen",
  richiesta: "Die Regie <b>„{0}“</b> möchte dein Spiel sehen und den Ton hören. Wenn du diese Verbindung nicht erwartet hast, tippe auf Ablehnen.",
  omt: "Lokales Netzwerk (OMT)", omt_desc: "Für VIOLA, OBS und andere Apps im selben Netzwerk. Nur eins von beiden zusammen mit der Code-Verbindung.",
  omt_attivo: "● OMT aktiv", omt_conferma: "Dein Spiel und sein Ton sind dann für alle OMT-Apps in deinem Netzwerk sichtbar (VIOLA, OBS, vMix…), ohne Code. Das braucht beim Spielen mehr Prozessorleistung. Eine aktive Code-Verbindung wird geschlossen. Einschalten?",
  attiva: "Einschalten", annulla: "Abbrechen",
  fps60: "60 Bilder pro Sekunde", fps60_si: "Flüssiger, braucht mehr Bandbreite (gilt sofort)", fps60_no: "30 Bilder pro Sekunde (gilt sofort)",
  cursore: "Mauszeiger anzeigen", cursore_desc: "Zeichnet den Zeiger ins gesendete Bild (verschwindet bei Stillstand)",
  viola: "<b>VIOLA</b> ist der Live-Videomischer von Lorelive für Windows und Mac: Multicam-Regie, Streaming, Aufnahme und Gäste aus der Ferne.",
  scopri: "VIOLA entdecken · lorelive.org/viola",
  nota: "Den Code bekommst du von der Person, die in VIOLA die Regie führt. Bild und Ton gehen direkt an ihren Computer.",
  avviso_consenso: "„{0}“ möchte dein Spiel sehen: öffne das Menü •••, um zu antworten.",
  codice_non_valido: "Ungültiger Code: frag die Regie danach (6–24 Buchstaben, Ziffern oder Bindestriche).",
  attesa_regia: "Warte, bis die Regie annimmt…", flatpak_mancante: "Flatpak wurde auf diesem System nicht gefunden.",
  primo_avvio: "Erster Start: Videokomponenten werden geladen (einige hundert MB)…",
  download_fallito: "Die Videokomponenten konnten nicht geladen werden: prüfe die Verbindung und versuche es erneut.",
  collegamento_server: "Verbindung zum Server…", chiuso_generico: "VIOLA Capture wurde beendet. Versuche es erneut oder prüfe den Code.",
  chiede_gioco: "„{0}“ möchte dein Spiel sehen.", collegato: "Mit der Regie verbunden.", in_onda: "Auf Sendung: die Regie sieht dein Spiel.",
  collegato_non_onda: "Mit der Regie verbunden (nicht auf Sendung).",
  regia_assente: "Die Regie ist nicht geöffnet oder der Code ist nicht aktiv: neuer Versuch…",
  regia_chiusa: "Die Regie hat VIOLA geschlossen: warte auf die Rückkehr.",
  av_codice_chiuso: "Verbindung zur Regie geschlossen: nur eine Ausgabe gleichzeitig.",
  av_omt_spento: "Lokales Netzwerk (OMT) ausgeschaltet: nur eine Ausgabe gleichzeitig.",
  omt_avvio: "Start…", omt_fermo: "OMT wurde beendet (Code {0}).", omt_collegati: "verbunden: {0}",
};

const TESTI: Record<Lingua, Testi> = { it, en, es, pt, fr, de };
const L = lingua();

export function t(k: string, ...arg: (string | number)[]): string {
  let s = TESTI[L][k] ?? en[k] ?? k;
  arg.forEach((a, i) => { s = s.split(`{${i}}`).join(String(a)); });
  return s;
}

// messaggi del backend: «@chiave|arg1|arg2»; un testo senza @ (es. dal server) resta com'è
export function msg(m: string): string {
  if (!m || m[0] !== "@") return m || "";
  const [k, ...arg] = m.slice(1).split("|");
  if (k === "omt_info") {
    const [nome, ind, n] = arg;
    return [nome, ind, n !== undefined && n !== "" ? t("omt_collegati", n) : ""].filter(Boolean).join(" · ");
  }
  return t(k, ...arg);
}

export const LINGUA = L;
