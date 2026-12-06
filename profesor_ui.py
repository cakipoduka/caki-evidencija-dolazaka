"""
CAKI — profesor_ui.py  (26.9.2026.)
Portal za profesore / instruktore: JEDNA prijava (ime + osobna lozinka iz taba Nastavnici),
u karticama: ✅ Dolasci (grupni termini) · 🎓 Matura · 📝 Instrukcije · 📄 Mjesečni izvještaj.

🎓 Matura (26.9.2026.): profesor bilježi dolaske za svoju kantu (dan × termin × učionica) iz
rasporeda koji admin složi u 🎓 Raspored Matura. Vidi samo kante svojih predmeta
(Nastavnici.predmeti). Datum slobodan, najviše ROK_PROFESOR_DANA (14) dana unatrag.
"Držim sat umjesto kolege" = zamjena (bilježi se u Zamjene log).

Koriste ga caki-evidencija-dolazaka.py (glavna adresa) i pages/2_Instrukcije.py (stari link).

2.10.2026.: ✅ Dolasci — profesor vidi samo SVOJE grupe Upisa (Grupe.redovni_nastavnik); grupe kolega tek
kad odabere "Držim sat umjesto kolege". Nova kartica 🏫 Zauzetost učionica: tjedni pregled samo s oznakom
"ZAUZETO – MATURA / UPISI" (bez programa, profesora i učenika) — da se instrukcije ne dogovaraju tada.

3.10.2026.: 📝 Instrukcije — profesor bira SAMO učenike koji su mu dodijeljeni (tab Dodjele, dodjeljuju admini);
nova kartica 👩‍🎓 Moji učenici (kontakt samo ako ga admin dopusti); status termina (📅 Zakazan, ✅ Održan,
otkazivanje, nadoknada); 📒 bilješka sa sata (vidi i roditelj) može se ispraviti do ROK_PROFESOR_DANA dana;
📄 izvještaj prikazuje i profesorov honorar (samo njegov iznos).

13.10.2026.: nova kartica 🗓️ Dostupnost (profesor unosi tjedne slobodne termine za nove instrukcije, do 2 okvira dnevno,
oblik Uživo/Online/Oboje, "ne primam nove učenike"; admin to vidi uz upite; logika u dostupnost_profesora.py).

13.10.2026.: nova kartica 📥 Novi upiti (profesor vidi otvorene upite za instrukcije BEZ imena i kontakta, javlja
"Preuzimam" / "Ne mogu"; više profesora može preuzeti isti upit, dodjeljuje admin; logika u upiti_instrukcije.py).

17.10.2026.: nova kartica 📅 Kalendar centra (ugrađen dijeljeni Google kalendar centra, samo za
gledanje; uređivanje ostaje u Google kalendaru, mjerodavna zauzetost učionica je 🏫 Zauzetost učionica).

12.10.2026.: nova prva kartica 🏠 Danas (danasnji sati, sati koji čekaju upis i do kada, instrukcije bez
statusa, status izvještaja; logika u profesor_danas.py); cijeli portal je layout="wide".

Privatnost: profesor NIKAD ne vidi cijene, iznose ni ponude. Vidi samo svoje instrukcije i je li
termin plaćen (✅). Naplatu gotovinom smije evidentirati samo profesor s ovlaštenjem
(Nastavnici.naplata_gotovinom = Da, postavlja admin).
"""
import base64   # noqa: F401  (ostaje — koristi se u drugim dijelovima portala)
import json
import urllib.parse
from datetime import date, timedelta

import streamlit.components.v1 as _components

import pandas as pd
import streamlit as st

import profesor_danas as _danas
import dostupnost_profesora as _dost
import upiti_instrukcije as _upiti
import sat_biljeska as _sat
import komentar_napretka as _osvrt   # 21.10.2026.: ✍️ osvrt roditelju (baza fraza, bez AI-a)
import komentar_ai as _ai            # 21.10.2026.: 🤖 „Sastavi ljepše" na iste fraze (opcionalno)
import uputa_u_aplikaciji as _uputa  # 21.10.2026.: upute UNUTAR portala (sklopivi blok)
import caki_stil as stil             # 31.10.2026.: CAKI tema (jedna datoteka)  # noqa: F401
import caki_tema as tema             # 3.11.2026.: tema kao CRM admin (IBM Plex Sans) + traka kartica

from pipeline_upisi import (
    DODJELE_TAB,
    HONORARI_TAB,
    IZVJESTAJI_TAB,
    OTKAZ_SATI,
    POLJA_ISPRAVKA,   # noqa: F401  (dokumentira što se smije ispraviti)
    ROK_ISPRAVKA_SATI,
    VREMENA_TERMINA,
    OZNAKE_STATUSA_TERMINA,
    STATUSI_TERMINA,
    aktivne_dodjele,
    centi_u_tekst,
    promijeni_status_termina,
    ucenici_profesora,
    uredi_biljesku_sata,
    whatsapp_link,
    DANI_U_TJEDNU,
    blok_aktivan_na_datum,
    blokovi_zauzetosti,
    html_tjedne_mreze,
    naziv_ucionice_centra,
    oznaka_ucionice,
    ponedjeljak_tjedna,
    razdoblje_grupe_upisa,
    ucitaj_praznike,
    ucitaj_razdoblja,
    INSTRUKCIJE_OBLICI,
    INSTRUKCIJE_PREDMETI,
    INSTRUKCIJE_TRAJANJA,
    MJESECI_HR,
    ROK_PROFESOR_DANA,
    SEZONA,
    datum_u_roku,
    kante_za_profesora,
    labela_kante,
    matura_kante,
    naziv_taba_rasporeda_mature,
    postojeci_dolasci,
    predmeti_nastavnika,
    BLOKOVI_TAB,
    blokovi_nastavnika,
    grupe_nastavnika_s_blokom,
    slobodni_blokovi,
    preuzmi_blok,
    otpusti_blok,
    datumi_grupe_upisa,      # 6.12.2026.: PRELOG 2027 — izmjenične nedjelje
    kvote_programa,
    mjesta_grupe,
    preuzmi_mjesto,
    program_ima_blokove,
    stanje_kvota,
    vrati_mjesto,
    NAJAM_TAB,
    PROFILI_PROFESORA_TAB,
    UCIONICE_CENTRA,
    blok_iz_unosa_grupe,
    je_ispravno_vrijeme,
    je_najmoprimac,
    najam_sazetak,
    najam_termini,
    opcija_ucionice_upisi,
    otkazi_najam,
    otkazi_termin,
    otkazani_po_kljucu,
    provjeri_grupu_upisa,
    upisi_najam,
    zadnji_datum_dana,
    PLACENO_GOTOVINOM,
    STATUSI_ZA_OBRACUN,
    STUPNJEVI_SKOLOVANJA_INSTR,
    _load_opcionalno,
    dodaj_instrukciju_termin,
    get_gspread_client,
    izvjestaj_instruktora,
    load_izvjestaji,
    PROGRAMI_NASTAVNIKA,
    je_admin_nastavnik,
    obrisi_termin_instrukcija,
    isti_termini,            # 2.12.2026.: upozorenje na dupli upis
    smije_ispraviti_termin,
    smije_obrisati_termin,   # 2.12.2026.: Zakazan termin profesor briše bilo kad
    uredi_termin_instrukcija,
    nastavnik_radi_program,
    nastavnici_aktivni,   # noqa: F401  (ostaje za ostale dijelove portala)
    nastavnik_po_prijavi,
    oznaci_naplatu_gotovinom,
    posalji_izvjestaj_instruktora,
    pretrazi_ucenike,
    provjeri_lozinku_instruktora,
    roster_grupe,
    sada_zagreb,
    smije_naplatu_gotovinom,
    spremi_cijeli_termin,
)


import secrets_json as _sj  # 21.10.2026.: tolerantno čitanje JSON-a iz Secrets
@st.cache_resource
def _init_sheet():
    sa_info = _sj.ucitaj(st, "GOOGLE_SERVICE_ACCOUNT_JSON")
    return get_gspread_client(sa_info).open_by_key(st.secrets["SHEET_ID"])


@st.cache_data(ttl=60)
def _ucitaj(naziv: str) -> pd.DataFrame:
    return _load_opcionalno(_init_sheet(), naziv)


def _poruka(vrsta, tekst):
    st.session_state["_prof_poruka"] = (vrsta, tekst)


# ------------------------------------------------------------------ 📚 teme, ocjena sata, zadaća (17.10.2026.)

def _kljuc_baze(predmet: str, stupanj: str) -> str:
    """Secret s ID-em Sheeta baze zadataka za taj predmet (BAZA_SHEET_ID_*), ili ''."""
    p = str(predmet or "").strip().lower()
    if p.startswith("matemat"):
        return "BAZA_SHEET_ID_MATEMATIKA_OS" if "osnov" in str(stupanj or "").lower() else "BAZA_SHEET_ID_MATEMATIKA"
    if p.startswith("fizik"):
        return "BAZA_SHEET_ID_FIZIKA"
    return ""


@st.cache_data(ttl=3600, show_spinner=False)
def _popis_tema(predmet: str, stupanj: str) -> list:
    """Teme za izbornik iz šifrarnika baze zadataka. Ako secret/pristup ne postoji → [] (slobodan unos)."""
    kljuc = _kljuc_baze(predmet, stupanj)
    try:
        if not kljuc or not str(st.secrets.get(kljuc, "")).strip():
            return []
        sa_info = _sj.ucitaj(st, "GOOGLE_SERVICE_ACCOUNT_JSON")
        baza = get_gspread_client(sa_info).open_by_key(str(st.secrets[kljuc]).strip())
        return _sat.popis_tema(_sat.ucitaj_sifrarnik(baza))
    except Exception:
        return []


def _polja_sata(kljuc: str, predmet: str, stupanj: str, teme0=(), ocjena0: str = "", zadaca0: bool = False):
    """Widgeti: teme, ocjena sata, zadaća zadana. Vraća (teme_lista, ocjena, zadaca_zadana)."""
    opcije = _popis_tema(predmet, stupanj)
    spremljene = list(teme0)
    sve = list(dict.fromkeys(opcije + [t for t in spremljene if t in opcije]))
    st.markdown("**📚 Što smo radili na satu**")
    teme = st.multiselect("Teme i podcjeline", sve, default=[t for t in spremljene if t in sve], key=f"{kljuc}_teme",
                          placeholder="Odaberi iz popisa (možeš upisati za pretraživanje)",
                          help="Popis dolazi iz baze zadataka." if opcije else
                          "Popis tema za ovaj predmet još nije povezan — upiši teme ručno ispod.")
    ostale = ", ".join(t for t in spremljene if t not in sve)
    dodatne = st.text_input("Druge teme (slobodan tekst, zarezom)", value=ostale, key=f"{kljuc}_teme_txt")
    c1, c2 = st.columns(2)
    ocjena = c1.radio("Kako je prošao sat", ["", "+", "-"], index=["", "+", "-"].index(ocjena0) if ocjena0 in ("+", "-") else 0,
                      format_func=lambda x: {"": "— (bez ocjene)", "+": "➕ dobro", "-": "➖ slabije"}[x], horizontal=True,
                      key=f"{kljuc}_ocjena", help="Vidite samo vi i admin. Roditelj ocjenu ne vidi.")
    zadaca = c2.checkbox("📝 Zadana zadaća", value=zadaca0, key=f"{kljuc}_zadaca",
                         help="Na sljedećem satu označit ćete je li napravljena.")
    return teme + [x.strip() for x in dodatne.split(",") if x.strip()], ocjena, zadaca


def _blok_zadaca_na_cekanju(sheet, nastavnik, ucenik_id, kljuc: str, df_instr):
    """Prije novog sata: je li napravljena zadaća zadana na prethodnom satu (profesor označava na sljedećem satu)."""
    z = _sat.zadaca_na_cekanju(df_instr, ucenik_id)
    if not z:
        return
    with st.container(border=True):
        st.markdown(f"📝 **Zadaća zadana {z['datum'].strftime('%d.%m.%Y.')}**"
                    + (f" ({z['predmet']})" if z["predmet"] else "") + " — je li napravljena?")
        if z["teme"]:
            st.caption(f"Teme tog sata: {z['teme'].replace(' ; ', ', ')}")
        a, b = st.columns([3, 1])
        izbor = a.radio("Zadaća", _sat.ZADACA_STATUSI, horizontal=True, label_visibility="collapsed",
                        format_func=lambda x: {"Da": "✅ Napravljena", "Djelomično": "🟡 Djelomično",
                                               "Ne": "❌ Nije napravljena"}[x], key=f"zad_{kljuc}_{z['termin_id']}")
        if b.button("💾 Spremi", key=f"zad_s_{kljuc}_{z['termin_id']}"):
            try:
                _sat.oznaci_zadacu(sheet, z["termin_id"], izbor, nastavnik, df_instr, _ucitaj(DODJELE_TAB))
                _poruka("success", "Zadaća označena.")
            except ValueError as e:
                _poruka("error", str(e))
            st.cache_data.clear()
            st.rerun()


# ------------------------------------------------------------------ prijava

def _prijava():
    if st.session_state.get("instruktor_prijavljen"):
        return st.session_state["instruktor_prijavljen"]
    st.title("🎓 CAKI — portal za profesore")
    df_n = _ucitaj("Nastavnici")
    if df_n.empty:
        st.error("Tab 'Nastavnici' još nije postavljen u Sheetu — javite adminu.")
        st.stop()
    # 21.10.2026. (Cakijev zahtjev): nema padajuće liste imena — profesor sam upiše ime i prezime.
    # Mala/velika slova, višak praznina i dijakritika se ne gledaju ("ivan horvat" = "Ivan Horvat").
    with st.form("prijava"):
        ime_upisano = st.text_input("Ime i prezime", placeholder="npr. Ivan Horvat",
                                    help="Upišite ime i prezime kako vas je admin upisao u sustav.")
        lozinka = st.text_input("Vaša lozinka", type="password")
        if st.form_submit_button("Prijava", type="primary"):
            ime = nastavnik_po_prijavi(df_n, ime_upisano, lozinka)
            if ime:
                st.session_state["instruktor_prijavljen"] = ime
                st.rerun()
            st.error("Ime i prezime ili lozinka nisu točni. Ako ste tek dobili pristup ili ne znate "
                     "kako ste upisani, javite se adminu.")
    st.stop()


# ------------------------------------------------------------------ ✅ dolasci

def _kartica_dolasci(sheet, nastavnik):
    _uputa.prikazi(st, "dolasci")
    # 18.10.2026.: sada_zagreb(), ne date.today() — server je u UTC-u, pa je profesor nakon
    # ponoći po našem vremenu dobivao prethodni dan i "nema aktivnih termina".
    odabrani_datum = st.date_input("Datum termina", value=sada_zagreb().date(),
                                   format="DD.MM.YYYY")
    dan_naziv = DANI_U_TJEDNU[odabrani_datum.weekday()]
    df_grupe, df_rez, df_ucenici = _ucitaj("Grupe"), _ucitaj("Rezervacije"), _ucitaj("Učenici")
    if df_grupe.empty:
        st.info("Grupe još nisu postavljene.")
        return
    grupe_danas = df_grupe[(df_grupe["dan"] == dan_naziv) & (df_grupe["aktivna"].astype(str).str.lower() == "da")]
    # samo grupe koje taj datum traju (Razdoblja_termina: prvi termin + broj termina; prazno = cijela sezona)
    if not grupe_danas.empty:
        razdoblja, praznici = _razdoblja_i_praznici()
        traju = []
        for _, g in grupe_danas.iterrows():
            od, do, _broj = razdoblje_grupe_upisa(g, razdoblja, praznici)
            # 6.12.2026.: grupa sa zadanim popisom datuma (PRELOG izmjenične nedjelje) traje samo tada
            traju.append(blok_aktivan_na_datum({"datum_od": od, "datum_do": do,
                                                "datumi": datumi_grupe_upisa(g.get("grupa_id"), razdoblja)},
                                               odabrani_datum))
        grupe_danas = grupe_danas[traju]
    if grupe_danas.empty:
        st.info(f"Nema aktivnih termina za {dan_naziv.lower()}.")
        return
    # 2.10.2026.: profesor vidi samo SVOJE grupe; tuđe tek kad drži sat umjesto kolege
    redovni_stupac = grupe_danas.get("redovni_nastavnik", pd.Series("", index=grupe_danas.index)).astype(str)
    # 18.10.2026.: grupa je "moja" i kad nisam redovni nastavnik, ali toga dana držim blok u njoj
    # (višepredmetni termin, npr. PRELOG — v. kartica 🧩 Moji blokovi).
    s_blokom = grupe_nastavnika_s_blokom(_ucitaj(BLOKOVI_TAB), nastavnik, odabrani_datum)
    je_moja = (redovni_stupac == nastavnik) | grupe_danas["grupa_id"].astype(str).isin(s_blokom)
    moje_g, ostale_g = grupe_danas[je_moja], grupe_danas[~je_moja]
    nacin = st.radio("Sat", ["moje", "zamjena"], horizontal=True, key="dol_nacin",
                     format_func={"moje": f"⭐ Moje grupe ({len(moje_g)})",
                                  "zamjena": f"🔄 Držim sat umjesto kolege ({len(ostale_g)})"}.get)
    izbor_g = (moje_g if nacin == "moje" else ostale_g).sort_values("vrijeme")
    if izbor_g.empty:
        st.info(f"Nemate svojih grupa za {dan_naziv.lower()}. Grupe bez upisanog nastavnika su pod "
                "\"Držim sat umjesto kolege\" — javite adminu da vas upiše kao redovnog nastavnika."
                if nacin == "moje" else "Nema drugih grupa taj dan.")
        return
    opcije = {f"{g['program']} — {g['vrijeme']} ({naziv_ucionice_centra(oznaka_ucionice(g['ucionica']))})"
              + (f" · {g.get('redovni_nastavnik', '') or 'bez nastavnika'}" if nacin == "zamjena" else ""): g["grupa_id"]
              for _, g in izbor_g.iterrows()}
    grupa_id = opcije[st.selectbox(f"Grupa ({dan_naziv})", options=list(opcije))]
    grupa_red = grupe_danas[grupe_danas["grupa_id"] == grupa_id].iloc[0]
    upisani_redovni = str(grupa_red.get("redovni_nastavnik", "") or "")
    redovni = upisani_redovni or nastavnik   # grupa bez redovnog nastavnika → nije zamjena
    danas_predaje = st.text_input("Danas predaje", value=nastavnik)
    if upisani_redovni and danas_predaje != upisani_redovni:
        st.warning(f"⚠ Zamjena — redovni nastavnik je {upisani_redovni}. Bilježi se automatski.")

    if _otkazivanje_termina(sheet, nastavnik, grupa_id, odabrani_datum):
        return          # otkazan termin se ne evidentira

    roster = roster_grupe(df_rez, grupa_id)
    if roster.empty:
        st.info("Nema potvrđenih učenika u ovoj grupi.")
        return
    st.markdown(f"#### Popis učenika ({len(roster)})")
    oznake = {"1": "✅ Prisutan", "0": "❌ Odsutan", "2": "💻 Online"}
    statusi = {}
    for _, r in roster.iterrows():
        c1, c2 = st.columns([2, 3])
        c1.write(r["ime_djeteta"])
        # 7.11.2026.: zadano je ODSUTAN (index=1) — prisutnost se označava prozivkom
        statusi[r["ucenik_id"]] = c2.radio("status", ["1", "0", "2"], index=1, format_func=oznake.get, horizontal=True,
                                           key=f"dol_{grupa_id}_{r['ucenik_id']}_{odabrani_datum}",
                                           label_visibility="collapsed")

    kljuc_g = f"gosti_{grupa_id}_{odabrani_datum}"
    gosti = st.session_state.setdefault(kljuc_g, {})
    with st.expander("➕ Dodaj gosta (učenik iz druge grupe)"):
        upit = st.text_input("Pretraži po imenu", key=f"gost_upit_{grupa_id}")
        if upit:
            vec = set(roster["ucenik_id"]) | set(gosti)
            nadjeni = df_ucenici[df_ucenici["ime_djeteta"].str.contains(upit, case=False, na=False)
                                 & ~df_ucenici["ucenik_id"].isin(vec)]
            for _, u in nadjeni.head(10).iterrows():
                if st.button(f"Dodaj: {u['ime_djeteta']} ({u['ucenik_id']})", key=f"gost_{grupa_id}_{u['ucenik_id']}"):
                    njegova = df_rez[(df_rez["ucenik_id"] == u["ucenik_id"]) & (df_rez["status"] == "Potvrđeno")]
                    gosti[u["ucenik_id"]] = {"ime": u["ime_djeteta"], "status": "1",
                                             "maticna": njegova.iloc[0]["grupa_id"] if not njegova.empty else "Nepoznato"}
                    st.rerun()
    for uid, podaci in list(gosti.items()):
        g1, g2, g3 = st.columns([2, 2, 1])
        g1.write(f"{podaci['ime']} 🔄")
        podaci["status"] = g2.radio("gost", ["1", "2"], format_func=oznake.get, horizontal=True,
                                    key=f"gost_st_{uid}_{odabrani_datum}", label_visibility="collapsed")
        if g3.button("🗑️", key=f"gost_del_{uid}_{odabrani_datum}"):
            del gosti[uid]
            st.rerun()

    if st.button("💾 Spremi dolazak", type="primary", key=f"spremi_dol_{grupa_id}"):
        spremi_cijeli_termin(
            sheet, grupa_id, str(odabrani_datum), danas_predaje, redovni,
            [{"ucenik_id": r["ucenik_id"], "ime_djeteta": r["ime_djeteta"], "status": statusi[r["ucenik_id"]]}
             for _, r in roster.iterrows()],
            [{"ucenik_id": uid, "ime_djeteta": p["ime"], "status": p["status"], "maticna_grupa": p["maticna"]}
             for uid, p in gosti.items()])
        _poruka("success", "Dolazak spremljen. Zakašnjele učenike možete dodati i spremiti ponovno.")
        st.cache_data.clear()
        st.rerun()


# ------------------------------------------------------------------ 🎓 matura

def _kartica_matura(sheet, nastavnik):
    _uputa.prikazi(st, "matura")
    df_ras = _ucitaj(naziv_taba_rasporeda_mature(SEZONA))
    kante = matura_kante(df_ras)
    if not kante:
        st.info("Raspored Mature još nije složen/spremljen — javite adminu.")
        return
    moje, ostale = kante_za_profesora(kante, nastavnik, predmeti_nastavnika(_ucitaj("Nastavnici"), nastavnik))
    nacin = st.radio("Sat", ["moje", "zamjena"], horizontal=True, key="mat_nacin",
                     format_func={"moje": f"⭐ Moje grupe ({len(moje)})",
                                  "zamjena": f"🔄 Držim sat umjesto kolege ({len(ostale)})"}.get)
    izbor = moje if nacin == "moje" else ostale
    if not izbor:
        st.info("Nemate upisanih grupa u rasporedu Mature — javite adminu." if nacin == "moje"
                else "Nema drugih grupa vaših predmeta.")
        return
    opcije = {labela_kante(k, s_profesorom=(nacin == "zamjena")): k for k in izbor}
    kanta = opcije[st.selectbox("Grupa (kanta iz rasporeda)", list(opcije), key=f"mat_kanta_{nacin}")]
    gid = kanta["grupa_id"]
    # 12.11.2026.: ISTO SUČELJE KAO U ADMIN CRM-u — tablica po grupama, svoji datumi, padajući izbor,
    # gost i „Svi prisutni”. Logika je u dolasci_tablica.py (kopija čistih funkcija iz CRM-a).
    import dolasci_tablica as _tab
    from pipeline_upisi import dolasci_matura
    termini, dolasci = _ucitaj("Termini"), _ucitaj("Dolasci")
    razdoblja, praznici = _razdoblja_i_praznici()
    if nacin == "zamjena" and kanta.get("profesor") and kanta["profesor"] != nastavnik:
        st.warning(f"🔄 Zamjena — u rasporedu je {kanta['profesor']}. Bilježi se automatski.")
    from pipeline_upisi import load_otkazane, otkazani_po_kljucu
    otkazani = otkazani_po_kljucu(load_otkazane(sheet))
    _tab.prikazi_grupu(st, sheet, kanta, dolasci_matura(termini, dolasci), sada_zagreb().date(),
                       razdoblja, praznici, termini, _ucitaj("Učenici"), nastavnik=nastavnik,
                       rok_dana=ROK_PROFESOR_DANA, key_prefix="mat", otkazani=otkazani)


# ------------------------------------------------------------------ 📝 instrukcije

# ------------------------------------------------------------------ ✍️ osvrt roditelju (21.10.2026.)
# Cakijeva odluka: prvo BAZA FRAZA (radi bez ijednog API poziva), AI dolazi kasnije kao gumb na isto.
# Profesor ne tipka ništa što sustav već zna — bira 3–5 rečenica i pošalje. Poruka ide u Moj CAKI
# (kartica 📈 Napredak), nikad mailom ni WhatsAppom, i nikad se ne šalje sama.

RAZDOBLJA_OSVRTA = {"Od zadnje poruke": 0, "Zadnjih 30 dana": 30, "Zadnjih 60 dana": 60, "Cijela suradnja": 3650}


@st.cache_data(ttl=300, show_spinner=False)
def _fraze_osvrta() -> list:
    return _osvrt.ucitaj_fraze(_init_sheet())


@st.cache_data(ttl=30, show_spinner=False)
def _poruke_osvrta():
    return _osvrt.ucitaj_poruke(_init_sheet())


def _osvrt_odabrane(po_id: dict, polja: list) -> list:
    """Sakupi označene fraze u jednom popisu (redoslijed unutar poruke određuje modul, ne sučelje)."""
    return [po_id[i] for i in polja if i in po_id]


def _blok_osvrt(nastavnik: str, u, imena_svi=()):
    """✍️ Napiši roditelju — unutar kartice učenika (👩‍🎓 Učenici)."""
    uid = str(u["ucenik_id"])
    df_poruke = _poruke_osvrta()
    zadnja = _osvrt.zadnja_poruka(df_poruke, uid)
    naslov = "✍️ Napiši roditelju"
    if zadnja:
        naslov += f" — zadnji osvrt {zadnja.strftime('%d.%m.%Y.')}"
    with st.expander(naslov):
        st.caption("Poruka se sastavlja iz onoga što je **već upisano** (sati, zadaća, testovi, bilješke sa sata). "
                   "Odaberi rečenice klikom, po potrebi dopiši svojim riječima i pošalji. Poruka čeka u "
                   "**Moj CAKI → 📈 Napredak**; ne šalje se mailom ni WhatsAppom i nikad ne odlazi sama.")
        df_ucenici = _ucitaj("Učenici")
        ime = _osvrt.ime_iz_kartice(df_ucenici, uid) or str(u.get("ime_djeteta") or "")
        rod = _osvrt.rod_ucenika(df_ucenici, uid)
        if not rod:
            st.caption("ℹ️ Rod učenika nije upisan (admin: kartica učenika → 👤 Podaci → Rod). Rečenice tada "
                       "koriste muški oblik — „koncentriran” umjesto „koncentrirana”.")

        c_r, c_d = st.columns([1, 1])
        izbor_raz = c_r.selectbox("Razdoblje osvrta", list(RAZDOBLJA_OSVRTA), key=f"osv_raz_{uid}",
                                  help="Zadano je razdoblje od zadnje poslane poruke, da se ne ponavlja isto.")
        duljina = c_d.radio("Duljina", list(_osvrt.DULJINE), format_func=lambda k: _osvrt.DULJINE[k],
                            horizontal=True, key=f"osv_dulj_{uid}")
        danas = _osvrt.sada().date()
        if RAZDOBLJA_OSVRTA[izbor_raz] == 0:
            od, do = _osvrt.razdoblje_od_zadnje(df_poruke, uid, danas)
        else:
            od, do = danas - timedelta(days=RAZDOBLJA_OSVRTA[izbor_raz]), danas

        k = _osvrt.kartica_ucenika(_ucitaj("Instrukcije_termini"), _ucitaj("Rezultati_testova"), uid, od, do)
        k["predmet"] = str(u.get("predmet") or "")
        t = _osvrt.tekst_kartice(k)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("✅ Sati", t["sati"], help="Održani / ukupno evidentiranih u razdoblju.")
        m2.metric("📝 Zadaća", t["zadaca"])
        m3.metric("🧪 Testovi", t["test"])
        m4.metric("📈 Razlika", t["napredak"] or "—", help="Zadnji minus prvi test (postotni bodovi).")
        st.caption(f"Razdoblje: **{_osvrt.tekst_razdoblja(od, do)}** · {od.strftime('%d.%m.%Y.')} – "
                   f"{do.strftime('%d.%m.%Y.')}. Ništa se ne mijenja u podacima — ovo je samo prikaz.")

        fraze = _fraze_osvrta()
        po_id = {f["fraza_id"]: f for f in fraze}
        p = _osvrt.predlozi(k, fraze)
        for n in p["napomene"]:
            st.caption(n)

        cilj_txt = st.text_input("🎯 Cilj do sljedećeg osvrta (svojim riječima, kratko)", key=f"osv_ciljtekst_{uid}",
                                 placeholder="npr. samostalno provjeri rješenje prije predaje",
                                 help="Umeće se u rečenice cilja i savjeta za rad kod kuće. Bez ovoga te "
                                      "rečenice ne mogu se sastaviti (preskoče se).")
        cilj_txt = str(cilj_txt or "").strip()

        def _izbor(kljuc: str, naslov_polja: str, kategorije, predlozeno) -> list:
            opcije = [f["fraza_id"] for f in fraze if str(f.get("kategorija", "")) in kategorije]
            if not opcije:
                return []
            return st.multiselect(naslov_polja, opcije,
                                  default=[x["fraza_id"] for x in predlozeno if x["fraza_id"] in opcije],
                                  format_func=lambda i: _osvrt.oznaka_fraze(po_id.get(i, {})),
                                  key=f"osv_{kljuc}_{uid}")

        sel_dobro = _izbor("dobro", "✅ Što je dobro",
                           [_osvrt.DOBRO + ":" + d for d in _osvrt.DIMENZIJE_DOBRO], p["dobro"])
        sel_zapelo = _izbor("zapelo", "⚠️ Gdje je zapelo",
                            [_osvrt.ZAPELO + ":" + d for d in _osvrt.DIMENZIJE_ZAPELO] + [_osvrt.TESKO], p["zapelo"])
        sel_cilj = _izbor("cilj", "🎯 Kako to kažemo roditelju", [_osvrt.CILJ], p["cilj"])
        sel_kuce = _izbor("kuce", "🏠 Što pomaže kod kuće", [_osvrt.KOD_KUCE], p["kod_kuce"])

        # uvod i završetak se ne biraju ručno — uzme se prva rečenica koja se može popuniti
        _v = _osvrt.vrijednosti(k, ime=ime, cilj=cilj_txt, rod=rod)
        otv = _osvrt.prva(fraze, _osvrt.OTVARANJE, _v) or _osvrt.prva(fraze, _osvrt.OTVARANJE, {})
        zav = _osvrt.prva(fraze, _osvrt.ZAVRSETAK, _v) or _osvrt.prva(fraze, _osvrt.ZAVRSETAK, {})

        if st.button("🧩 Sastavi poruku", key=f"osv_sastavi_{uid}", type="primary"):
            odabrane = ([otv] if otv else []) + _osvrt_odabrane(po_id, sel_dobro + sel_zapelo + sel_cilj + sel_kuce) \
                + ([zav] if zav else [])
            tekst_s, upoz = _osvrt.sastavi_tekst(k, odabrane, ime=ime, cilj=cilj_txt, rod=rod, duljina=duljina)
            st.session_state[f"osv_tekst_{uid}"] = tekst_s
            st.session_state[f"osv_fraze_{uid}"] = [f["fraza_id"] for f in odabrane]
            st.session_state[f"osv_sastav_{uid}"] = upoz

        for u_ in st.session_state.get(f"osv_sastav_{uid}", []):
            st.warning(u_, icon="⚠️")
        tekst = st.text_area("Poruka roditelju (možeš slobodno urediti)", key=f"osv_tekst_{uid}", height=180,
                             placeholder="Označi rečenice i klikni „🧩 Sastavi poruku” — ili ovdje upiši svoj tekst.")

        # 21.10.2026.: 🤖 AI uglančavanje ISTIH podataka — model NE dobiva ime (v. komentar_ai.py).
        # Gumb se prikaže samo kad je ključ u Secrets, pa ništa ne puca dok ga Caki ne postavi.
        if _ai.ima_kljuc(st):
            if st.button("🤖 Sastavi ljepše", key=f"osv_ai_btn_{uid}",
                         help="Model prepiše iste podatke i tvoje odabrane rečenice ljepšim stilom. "
                              "Ne dobiva ime djeteta — ono se ubacuje ovdje, u aplikaciji. Ti pregledaš i "
                              "možeš urediti prije slanja."):
                odabrane_ai = ([otv] if otv else []) \
                    + _osvrt_odabrane(po_id, sel_dobro + sel_zapelo + sel_cilj + sel_kuce) \
                    + ([zav] if zav else [])
                payload = _ai.sastavi_payload(k, ime_ucenika=ime, rod=rod, cilj=cilj_txt,
                                              fraze=odabrane_ai, duljina=duljina)
                try:
                    with st.spinner("Model piše…"):
                        rez_ai = _ai.sastavi(payload, ime_ucenika=ime, rod=rod,
                                             pozovi=_ai.napravi_pozivatelja(st))
                    st.session_state[f"osv_tekst_{uid}"] = rez_ai["tekst"]
                    st.session_state[f"osv_ai_{uid}"] = rez_ai
                    st.session_state[f"osv_fraze_{uid}"] = [f["fraza_id"] for f in odabrane_ai]
                except Exception as e_ai:                      # noqa: BLE001 — AI ne smije rušiti karticu
                    _poruka("error", f"AI nije odgovorio: {e_ai}")
                    st.rerun()
        else:
            st.caption("🤖 Gumb „Sastavi ljepše” prikaže se kad je u Secrets postavljen ključ.")

        ai_info = st.session_state.get(f"osv_ai_{uid}") or {}
        for w_ai in ai_info.get("upozorenja", []):
            st.warning(w_ai, icon="🤖")
        if ai_info.get("tekst"):
            st.caption("🤖 Sastavljeno uz pomoć iz tvojih podataka i odabranih rečenica — pregledaj prije "
                       "slanja, tekst je tvoj.")

        imena = [x for x in (imena_svi or ()) if _t_ime(x) != _t_ime(ime)]
        blokira, upozorenja = _osvrt.provjeri_tekst(tekst, ime_ucenika=ime, druga_imena=imena)
        for b in blokira:
            st.error(b, icon="🚫")
        for w in upozorenja:
            st.warning(w, icon="⚠️")
        if st.button("📤 Pošalji roditelju", key=f"osv_posalji_{uid}", disabled=bool(blokira),
                     help="Poruka se upisuje u Napredak_poruke i odmah se vidi u Moj CAKI. Prije slanja je "
                          "provjeri još jednom — nakon slanja roditelj je vidi."):
            try:
                _osvrt.posalji_poruku(_init_sheet(), ucenik_id=uid, ime_djeteta=ime, nastavnik=nastavnik,
                                      tekst=tekst, predmet=str(u.get("predmet") or ""),
                                      program="INSTRUKCIJE", razdoblje_od=od, razdoblje_do=do,
                                      fraze=st.session_state.get(f"osv_fraze_{uid}", []),
                                      izvor="pomoc" if (st.session_state.get(f"osv_ai_{uid}") or {}).get("tekst")
                                      else "fraze",
                                      model=(st.session_state.get(f"osv_ai_{uid}") or {}).get("model", ""))
                for k_ in (f"osv_tekst_{uid}", f"osv_fraze_{uid}", f"osv_sastav_{uid}", f"osv_ai_{uid}"):
                    st.session_state.pop(k_, None)
                _poruka("success", f"Osvrt poslan — {ime} ga vidi u Moj CAKI → 📈 Napredak.")
            except ValueError as e_o:
                _poruka("error", str(e_o))
            st.cache_data.clear()
            st.rerun()


def _t_ime(v) -> str:
    return str(v or "").strip().lower()


def _moji_ucenici(nastavnik) -> pd.DataFrame:
    return ucenici_profesora(_ucitaj(DODJELE_TAB), _ucitaj("Učenici"), nastavnik, sada_zagreb().date())


def _opcije_ucenika(moji) -> dict:
    """21.10.2026. (Cakijev zahtjev): u izborniku piše SAMO ime i prezime — šifra učenika se
    profesoru više ne prikazuje. Ako dva učenika imaju isto ime, dodaje se predmet (pa škola),
    a ako ni to ne razlikuje, broj — da izbornik nikad ne izgubi nijednog učenika."""
    imena = [str(r.get("ime_djeteta", "")).strip() for _, r in moji.iterrows()]
    opcije = {}
    for (_, r), ime in zip(moji.iterrows(), imena):
        oznaka = ime or str(r.get("ucenik_id", ""))
        if imena.count(ime) > 1:
            dodatak = str(r.get("predmet") or "").split(", ")[0] or str(r.get("skola") or "")
            if dodatak:
                oznaka = f"{ime} — {dodatak}"
        osnovno, k = oznaka, 2
        while oznaka in opcije:
            oznaka, k = f"{osnovno} ({k})", k + 1
        opcije[oznaka] = r
    return opcije


def _kartica_moji_ucenici(nastavnik):
    _uputa.prikazi(st, "moji_ucenici")
    st.caption("Učenici koje vam je dodijelio admin. Kontakt vidite samo kad je dopušten (za prvi dogovor). "
               "Podatke ne prepisujte u privatni imenik i ne dijelite ih dalje.")
    moji = _moji_ucenici(nastavnik)
    if moji.empty:
        st.info("Nemate dodijeljenih učenika — javite adminu.")
        return
    imena_moji = [str(x) for x in moji.get("ime_djeteta", [])]
    for _, u in moji.iterrows():
        with st.container(border=True):
            st.markdown(f"**{u['ime_djeteta']}** · {u['predmet'] or 'svi predmeti'}"
                        + (f" · {u['skola']}" if u["skola"] else ""))
            if u["napomena_za_profesora"]:
                st.caption(f"📌 {u['napomena_za_profesora']}")
            if u["kontakt_dopusten"] == "Da":
                c1, c2 = st.columns(2)
                if u["mobitel_roditelja"]:
                    c1.link_button(f"📲 Roditelj {u['ime_roditelja']}".strip(), whatsapp_link("", u["mobitel_roditelja"]))
                    c1.caption(f"📞 {u['mobitel_roditelja']}")
                if u["mobitel_djeteta"]:
                    c2.link_button("📲 Učenik", whatsapp_link("", u["mobitel_djeteta"]))
                    c2.caption(f"📞 {u['mobitel_djeteta']}")
            else:
                st.caption("🔒 Kontakt nije dopušten — termin dogovara admin.")
            povijest = _sat.povijest_ucenika(_ucitaj("Instrukcije_termini"), u["ucenik_id"])
            if not povijest.empty:
                with st.expander(f"📚 Povijest sati i obrađene teme ({len(povijest)})"):
                    st.caption("Svi dosadašnji sati ovog učenika (i kod drugih profesora, bez imena i plaćanja).")
                    st.dataframe(povijest, hide_index=True, width="stretch")
            _blok_osvrt(nastavnik, u, imena_moji)


# ------------------------------------------------------------------ 👩‍🎓 Učenici (3.11.2026.) — učenik je centar

_DANI = ("pon", "uto", "sri", "čet", "pet", "sub", "ned")


def _dan_datum(v) -> str:
    """'2026-11-06' → 'pet 6.11.'"""
    try:
        d = date.fromisoformat(str(v)[:10])
    except (ValueError, TypeError):
        return str(v or "")[:10]
    return f"{_DANI[d.weekday()]} {d.day}.{d.month}."


def sazetak_ucenika(df_instr: pd.DataFrame, nastavnik: str, uid: str, danas=None) -> dict:
    """Za pločicu i zaglavlje učenika: sljedeći ugovoreni termin, zadnji održani sat (kod mene),
    broj mojih sati i čeka li zadaća provjeru. Čista funkcija (bez Streamlita)."""
    danas = danas or sada_zagreb().date()
    out = {"sljedeci": None, "zadnji": None, "broj_sati": 0, "ceka_potvrdu": 0}
    if df_instr is None or df_instr.empty or "ucenik_id" not in df_instr.columns:
        return out
    t = df_instr[(df_instr["ucenik_id"].astype(str) == str(uid)) & (df_instr.get("nastavnik", "") == nastavnik)]
    if t.empty:
        return out
    st_t = t["status_termina"].fillna("").astype(str) if "status_termina" in t.columns else pd.Series([""] * len(t), index=t.index)
    d = t["datum"].astype(str).str[:10]
    zak = t[(st_t == "Zakazan") & (d >= str(danas))]
    if not zak.empty:
        r = zak.assign(_d=d).sort_values(["_d", "vrijeme"] if "vrijeme" in zak.columns else ["_d"]).iloc[0]
        out["sljedeci"] = {"datum": str(r["datum"])[:10], "vrijeme": str(r.get("vrijeme", "") or ""),
                           "predmet": str(r.get("predmet", "") or "")}
    out["ceka_potvrdu"] = int(((st_t == "Zakazan") & (d < str(danas))).sum())
    odr = t[~st_t.isin(["Zakazan", "Otkazan na vrijeme"])]
    out["broj_sati"] = len(odr)
    if not odr.empty:
        r = odr.assign(_d=d).sort_values("_d").iloc[-1]
        out["zadnji"] = {"datum": str(r["datum"])[:10], "predmet": str(r.get("predmet", "") or ""),
                         "teme": str(r.get("teme", "") or "").replace(" ; ", ", ")}
    return out


def _chipovi_ucenika(saz: dict, zadaca) -> str:
    c = []
    if saz["sljedeci"]:
        s_ = saz["sljedeci"]
        c.append(tema.chip(f"Sljedeći: {_dan_datum(s_['datum'])} {s_['vrijeme']}".strip(), "b"))
    if saz["ceka_potvrdu"]:
        c.append(tema.chip(f"Čeka „Što je bilo?”: {saz['ceka_potvrdu']}", "o"))
    if zadaca:
        c.append(tema.chip("📝 Provjeri zadaću", "o"))
    if saz["zadnji"]:
        c.append(tema.chip(f"Zadnji sat: {_dan_datum(saz['zadnji']['datum'])}"))
    return " ".join(c)


def _otvori_ucenika(oznaka: str):
    st.session_state["instr_ucenik"] = oznaka


def _plocice_ucenika(opcije: dict, df_instr, nastavnik):
    """Kad učenik nije odabran: pregled svih mojih učenika (pločice), klik → kartica učenika."""
    stupci = st.columns(3, gap="medium")
    for i, (oznaka, u) in enumerate(opcije.items()):
        saz = sazetak_ucenika(df_instr, nastavnik, u["ucenik_id"])
        zad = _sat.zadaca_na_cekanju(df_instr, u["ucenik_id"])
        with stupci[i % 3]:
            with tema.kutija(f"uc_{i}"):
                tema.html_(f'<div class="kc-h3">{html_escape(u["ime_djeteta"])}</div>'
                           f'<div class="kc-muted kc-small">{html_escape(u["predmet"] or "svi predmeti")}'
                           + (f' · {html_escape(u["skola"])}' if u["skola"] else "") + '</div>'
                           f'<div class="kc-chips" style="margin-top:6px">{_chipovi_ucenika(saz, zad)}</div>')
                st.button("Otvori karticu →", key=f"pp_otvori_{i}", type="tertiary",
                          on_click=_otvori_ucenika, args=(oznaka,))


def _zaglavlje_ucenika(u, saz, zadaca):
    with tema.kutija("uc_zaglavlje"):
        a, b = st.columns([3, 2], vertical_alignment="top")
        with a:
            tema.html_(f'<div class="kc-h1">{html_escape(u["ime_djeteta"])}</div>'
                       f'<div class="kc-chips" style="margin:8px 0 4px">'
                       + tema.chip(u["predmet"] or "svi predmeti", "b")
                       + (tema.chip(u["skola"]) if u["skola"] else "") + " " + _chipovi_ucenika(saz, zadaca)
                       + '</div>')
            if u["napomena_za_profesora"]:
                st.caption(f"📌 {u['napomena_za_profesora']}")
        with b:
            if u["kontakt_dopusten"] == "Da":
                c1, c2 = st.columns(2)
                if u["mobitel_roditelja"]:
                    c1.link_button(f"📲 Roditelj {u['ime_roditelja']}".strip(), whatsapp_link("", u["mobitel_roditelja"]))
                    c1.caption(f"📞 {u['mobitel_roditelja']}")
                if u["mobitel_djeteta"]:
                    c2.link_button("📲 Učenik", whatsapp_link("", u["mobitel_djeteta"]))
                    c2.caption(f"📞 {u['mobitel_djeteta']}")
            else:
                st.caption("🔒 Kontakt nije dopušten — termin dogovara admin.")


def _kartica_ucenici(sheet, nastavnik, smije_gotovinu):
    """👩‍🎓 Učenici — popis mojih učenika; odabirom se otvara kartica učenika: zaglavlje, ➕ upis termina,
    ugovoreni i održani termini, povijest i teme, osvrt roditelju (sve na jednom mjestu)."""
    _uputa.prikazi(st, "moji_ucenici")
    moji = _moji_ucenici(nastavnik)
    if moji.empty:
        st.info("Nemate dodijeljenih učenika, pa ne možete upisati termin. Admin vas povezuje s učenikom. "
                "Javite se adminu.")
        return
    df_instr = _ucitaj("Instrukcije_termini")
    ima_status = "status_termina" in df_instr.columns
    opcije = _opcije_ucenika(moji)
    if st.session_state.get("instr_ucenik") not in [ODABERI_UCENIKA] + list(opcije):
        st.session_state["instr_ucenik"] = ODABERI_UCENIKA
    u_c1, u_c2 = st.columns([2, 3], vertical_alignment="bottom")
    odabir_u = u_c1.selectbox("Učenik (samo vaši)", options=[ODABERI_UCENIKA] + list(opcije), key="instr_ucenik")
    if odabir_u == ODABERI_UCENIKA:
        u_c2.caption("Odaberite učenika da biste upisali termin — ili kliknite karticu ispod.")
        st.caption("Učenici koje vam je dodijelio admin. Kontakt vidite samo kad je dopušten (za prvi dogovor). "
                   "Podatke ne prepisujte u privatni imenik i ne dijelite ih dalje.")
        _plocice_ucenika(opcije, df_instr, nastavnik)
        return
    u_c2.button("← Svi moji učenici", key="pp_svi_ucenici", type="tertiary",
                on_click=_otvori_ucenika, args=(ODABERI_UCENIKA,))
    u = opcije[odabir_u]
    saz = sazetak_ucenika(df_instr, nastavnik, u["ucenik_id"])
    zadaca = _sat.zadaca_na_cekanju(df_instr, u["ucenik_id"])
    _zaglavlje_ucenika(u, saz, zadaca)

    lijevo, desno = st.columns([3, 2], gap="medium")
    with lijevo:
        with tema.kutija("uc_upis"):
            tema.html_('<div class="kc-h3">➕ Upiši termin</div>')
            _obrazac_termina(sheet, nastavnik, smije_gotovinu, u, df_instr, ima_status)
    with desno:
        with tema.kutija("uc_ugovoreno"):
            if df_instr.empty or "nastavnik" not in df_instr.columns:
                tema.html_('<div class="kc-h3">📅 Ugovoreni termini</div><div class="kc-prazno">Nema ugovorenih termina.</div>')
            else:
                moji_u = df_instr[(df_instr["nastavnik"] == nastavnik)
                                  & (df_instr["ucenik_id"].astype(str) == str(u["ucenik_id"]))]
                if ima_status and (moji_u.get("status_termina", pd.Series(dtype=str)) == "Zakazan").any():
                    _ugovoreni_termini(sheet, nastavnik, smije_gotovinu, moji_u)
                else:
                    tema.html_('<div class="kc-h3">📅 Ugovoreni termini</div>'
                               '<div class="kc-prazno">Nema ugovorenih termina — upiši ga kao 📅 Zakazan.</div>')
        with tema.kutija("uc_povijest"):
            povijest = _sat.povijest_ucenika(df_instr, u["ucenik_id"])
            tema.html_(f'<div class="kc-h3">📚 Povijest sati i teme ({len(povijest)})</div>'
                       '<div class="kc-muted kc-small">Svi dosadašnji sati ovog učenika (i kod drugih profesora, '
                       'bez imena i plaćanja).</div>')
            if povijest.empty:
                tema.html_('<div class="kc-prazno">Još nema održanih sati.</div>')
            else:
                st.dataframe(povijest.head(8), hide_index=True, width="stretch")
                if len(povijest) > 8:
                    with st.expander(f"Svi sati ({len(povijest)})"):
                        st.dataframe(povijest, hide_index=True, width="stretch")
        with tema.kutija("uc_osvrt"):
            _blok_osvrt(nastavnik, u, [str(x) for x in moji.get("ime_djeteta", [])])
    with tema.kutija("uc_termini"):
        _pregled_termina(sheet, nastavnik, smije_gotovinu, df_instr, ima_status, uid=u["ucenik_id"], dio="ostalo")


def html_escape(v) -> str:
    import html as _h
    return _h.escape(str(v or ""))


# 21.10.2026. (Cakijev zahtjev): oblik plaćanja je obavezan na svakom upisu sata.
PLACANJE_GOTOVINA = "💵 Gotovina"
PLACANJE_NEPLACENO = "❌ Nije plaćeno"
PLACANJE_OPCIJE = [PLACANJE_GOTOVINA, PLACANJE_NEPLACENO]
NAPOMENA_GOTOVINA_NEOVLASTEN = "💵 Profesor javlja: plaćeno gotovinom — treba potvrda admina."


def _oznaka_placanja(placanje, smije_gotovinu) -> str:
    """Što ide u stupac placeno_oznaka_prof. Gotovinu smije zaključiti samo profesor s
    ovlaštenjem; kod ostalih termin ostaje neplaćen dok admin ne potvrdi uplatu (tako jedan
    pogrešan klik ne izbaci sat iz obračuna)."""
    return PLACENO_GOTOVINOM if (placanje == PLACANJE_GOTOVINA and smije_gotovinu) else "Ne"


def _napomena_s_gotovinom(napomena, placanje, smije_gotovinu) -> str:
    if placanje == PLACANJE_GOTOVINA and not smije_gotovinu:
        return (NAPOMENA_GOTOVINA_NEOVLASTEN + (" " + napomena if napomena else ""))[:1000]
    return napomena


def _sat_napomena_gotovina(sheet, termin_id, nastavnik):
    """Zakazani termin prebačen u Održan, profesor javlja gotovinu bez ovlaštenja → zapiši to
    adminu u internu napomenu (javna bilješka se ne dira)."""
    df = _ucitaj("Instrukcije_termini")
    red = df[df["termin_id"] == termin_id] if "termin_id" in df.columns else df.iloc[0:0]
    stara = str(red.iloc[0].get("napomena_interna", "")) if not red.empty else ""
    if NAPOMENA_GOTOVINA_NEOVLASTEN in stara:
        return
    uredi_biljesku_sata(sheet, termin_id, javna=str(red.iloc[0].get("napomena_javna", "")) if not red.empty else "",
                        interna=_napomena_s_gotovinom(stara, PLACANJE_GOTOVINA, False), nastavnik=nastavnik)


ODABERI_UCENIKA = "— unesi učenika —"


def _datum_ili_danas(v):
    """'2026-10-21' -> date; prazno ili neispravno -> danas."""
    try:
        return date.fromisoformat(str(v)[:10])
    except (ValueError, TypeError):
        return sada_zagreb().date()


def _blok_ispravak_termina(sheet, nastavnik, moji_t, ima_status):
    """21.10.2026. (Cakijev zahtjev): unutar ROK_ISPRAVKA_SATI (24 h) od upisa profesor sam
    ispravlja SVAKI detalj svog termina — ili ga briše ako je krivo upisan. Poslije toga ispravak
    radi admin (Caki/Neira), koji nema rok."""
    za_ispravak = [t for _, t in moji_t.iterrows() if smije_ispraviti_termin(t, nastavnik)[0]]
    if not za_ispravak:
        st.caption(f"✏️ Ispravak i brisanje termina mogući su {ROK_ISPRAVKA_SATI} h nakon upisa "
                   "(📅 zakazani termin možeš obrisati bilo kad, u Ugovorenim terminima). "
                   "Za stariji ispravak javite se adminu.")
        return
    # 2.12.2026.: otvoreno odmah i „brisanje" u naslovu — prije je gumb bio skriven u zatvorenom bloku
    with st.expander(f"✏️ Ispravak ili 🗑️ brisanje upisanog termina ({len(za_ispravak)} u roku od "
                     f"{ROK_ISPRAVKA_SATI} h)", expanded=True):
        st.caption("Možete promijeniti sve podatke ili obrisati termin ako je krivo upisan. "
                   f"Nakon {ROK_ISPRAVKA_SATI} h ispravak radi admin.")
        opcije_i = {f"{str(t['datum'])[:10]} {str(t.get('vrijeme', '') or '')} · {t['ime_djeteta']} · "
                    f"{t.get('predmet', '') or '—'}": t for t in za_ispravak}
        t = opcije_i[st.selectbox("Termin", list(opcije_i), key="isp_termin")]
        kljuc = f"isp_{t['termin_id']}"
        i1, i2, i3 = st.columns([2, 1, 1])
        n_datum = i1.date_input("Datum", value=_datum_ili_danas(t.get("datum")),
                                format="DD.MM.YYYY", key=f"{kljuc}_d")
        v_sad = str(t.get("vrijeme", "") or "")
        n_vrijeme = i2.selectbox("Vrijeme", [""] + VREMENA_TERMINA,
                                 index=([""] + VREMENA_TERMINA).index(v_sad) if v_sad in VREMENA_TERMINA else 0,
                                 format_func=lambda v: v or "—", key=f"{kljuc}_v")
        d_sad = str(t.get("duljina_min", "") or "")
        n_duljina = i3.selectbox("Trajanje (min)", INSTRUKCIJE_TRAJANJA,
                                 index=INSTRUKCIJE_TRAJANJA.index(int(d_sad)) if d_sad.isdigit()
                                 and int(d_sad) in INSTRUKCIJE_TRAJANJA else 1, key=f"{kljuc}_dulj")
        i4, i5 = st.columns(2)
        p_sad = str(t.get("predmet", "") or "")
        n_predmet = i4.selectbox("Predmet", INSTRUKCIJE_PREDMETI,
                                 index=INSTRUKCIJE_PREDMETI.index(p_sad) if p_sad in INSTRUKCIJE_PREDMETI else 0,
                                 key=f"{kljuc}_p")
        s_sad = str(t.get("stupanj_skolovanja", "") or "")
        n_stupanj = i5.selectbox("Stupanj školovanja", STUPNJEVI_SKOLOVANJA_INSTR,
                                 index=STUPNJEVI_SKOLOVANJA_INSTR.index(s_sad)
                                 if s_sad in STUPNJEVI_SKOLOVANJA_INSTR else 1, key=f"{kljuc}_st")
        i6, i7 = st.columns([3, 1])
        o_sad = str(t.get("oblik", "") or "")
        n_oblik = i6.radio("Oblik", INSTRUKCIJE_OBLICI, horizontal=True,
                           index=INSTRUKCIJE_OBLICI.index(o_sad) if o_sad in INSTRUKCIJE_OBLICI else 0,
                           key=f"{kljuc}_o")
        b_sad = str(t.get("broj_ucenika_u_grupi", "") or "1")
        n_broj = i7.number_input("U grupi", min_value=1, max_value=10,
                                 value=int(b_sad) if b_sad.isdigit() else 1, key=f"{kljuc}_b")
        n_status = str(t.get("status_termina", "") or "Održan")
        if ima_status:
            n_status = st.radio("Termin", STATUSI_TERMINA, horizontal=True,
                                format_func=OZNAKE_STATUSA_TERMINA.get,
                                index=STATUSI_TERMINA.index(n_status) if n_status in STATUSI_TERMINA else 0,
                                key=f"{kljuc}_s")
        n_jav = st.text_area("📒 Bilješka sa sata (vidi i roditelj)",
                             value=str(t.get("napomena_javna", "") or ""), key=f"{kljuc}_j")
        n_int = st.text_area("Napomena interna", value=str(t.get("napomena_interna", "") or ""),
                             key=f"{kljuc}_i")
        teme_i, ocjena_i, zadaca_i = _polja_sata(kljuc, n_predmet, n_stupanj,
                                                 teme0=_sat.teme_iz_teksta(t.get("teme", "")),
                                                 ocjena0=str(t.get("ocjena_sata", "") or ""),
                                                 zadaca0=str(t.get("zadaca_zadana", "") or "") == "Da")
        g1, g2 = st.columns([1, 1])
        if g1.button("💾 Spremi ispravak", key=f"{kljuc}_save", type="primary"):
            try:
                uredi_termin_instrukcija(sheet, t["termin_id"], {
                    "datum": str(n_datum), "vrijeme": n_vrijeme, "duljina_min": n_duljina,
                    "oblik": n_oblik, "broj_ucenika_u_grupi": n_broj if n_oblik == "Grupa" else "",
                    "predmet": n_predmet, "stupanj_skolovanja": n_stupanj, "status_termina": n_status,
                    "napomena_javna": n_jav, "napomena_interna": n_int}, nastavnik=nastavnik)
                if n_status not in _sat.STATUSI_BEZ_SATA:
                    _sat.spremi_sat(sheet, t["termin_id"], teme_i, ocjena_i, zadaca_i, nastavnik=nastavnik)
                _poruka("success", "Termin ispravljen.")
            except ValueError as e:
                _poruka("error", str(e))
            st.cache_data.clear()
            st.rerun()
        with g2.popover("🗑️ Obriši termin"):
            st.caption("Termin se briše trajno (koristi se kad je krivo upisan).")
            if st.button("Da, obriši", key=f"{kljuc}_del", type="primary"):
                try:
                    obrisi_termin_instrukcija(sheet, t["termin_id"], nastavnik=nastavnik)
                    _poruka("success", "Termin obrisan.")
                except ValueError as e:
                    _poruka("error", str(e))
                st.cache_data.clear()
                st.rerun()


def dupli_termini(df_instr: pd.DataFrame, nastavnik: str, ucenik_id, datum, vrijeme: str = "") -> pd.DataFrame:
    """2.12.2026.: termini ISTOG profesora s istim učenikom na isti dan (i u isto vrijeme, ako je
    zadano), bez otkazanih — za upozorenje prije spremanja novog termina.
    Povod: 4.11.2026. Juran je upisan triput (Održan, pa Zakazan, pa opet Održan) jer obrazac nije
    provjeravao postoji li termin već. Gledaju se samo vlastiti termini profesora: tuđe termine
    profesor ionako ne vidi (privatnost), a dupli upis je uvijek upis istog profesora."""
    if df_instr is None or df_instr.empty or "nastavnik" not in df_instr.columns:
        return pd.DataFrame()
    moji = df_instr[df_instr["nastavnik"].astype(str) == str(nastavnik)]
    return isti_termini(moji, ucenik_id, datum, vrijeme or "")


def poruka_duplikata(dupli: pd.DataFrame) -> str:
    """Tekst upozorenja za postojeće termine istog dana (v. dupli_termini)."""
    opisi = []
    for _, t in dupli.iterrows():
        st_ = str(t.get("status_termina", "") or "Održan")
        oznaka = OZNAKE_STATUSA_TERMINA.get(st_, st_).split(" (")[0]
        v = str(t.get("vrijeme", "") or "").strip()
        opisi.append(f"{oznaka}{' u ' + v if v else ''} ({str(t.get('predmet', '') or '—')})")
    tekst = "⚠️ Za ovog učenika taj dan već postoji termin: " + "; ".join(opisi) + "."
    if (dupli.get("status_termina", pd.Series(dtype=str)).astype(str) == "Zakazan").any():
        tekst += (" Ako je to taj isti sat, **ne upisuj novi** — označi zakazani desno u "
                  "📅 Ugovoreni termini → „Što je bilo?”.")
    else:
        tekst += " Ako je to taj isti sat, ne upisuj ga ponovno."
    return tekst


def _obrazac_termina(sheet, nastavnik, smije_gotovinu, u, df_instr, ima_status):
    """➕ Upis termina za JEDNOG učenika (3.11.2026.: obrazac je na kartici učenika — učenik je centar)."""
    uid, ime = u["ucenik_id"], u["ime_djeteta"]
    zadani_predmet = (u["predmet"].split(", ")[0] if u["predmet"] else "")
    _blok_zadaca_na_cekanju(sheet, nastavnik, uid, "novi", df_instr)
    # 3.11.2026.: NE clear_on_submit — kad spremanje padne na provjeri (npr. nije označeno plaćanje),
    # profesor ne smije izgubiti sve upisano. Nakon USPJEŠNOG spremanja obrazac se isprazni (novi ključ).
    with st.form(f"novi_termin_form_{st.session_state.get('pp_forma_n', 0)}", border=False):
        if ima_status:
            status = st.radio("Termin", STATUSI_TERMINA, horizontal=True, format_func=OZNAKE_STATUSA_TERMINA.get,
                              help=f"📅 Zakazan = budući termin (podsjetnik roditelju šalje admin dan prije). "
                                   f"Otkazivanje kasnije od {OTKAZ_SATI} h ili nedolazak se naplaćuje.")
        else:
            status = "Održan"
        # 21.10.2026.: kompaktnije — polja u stupcima, vrijeme iz izbornika (15 min, 8:00-21:30),
        # a „Oblik” i „Broj učenika u grupi” u istom redu (Cakijeve oznake na snimci zaslona).
        c1, c2, c3 = st.columns([2, 1, 1])
        datum = c1.date_input("Datum", value=sada_zagreb().date(), format="DD.MM.YYYY")
        vrijeme = c2.selectbox("Vrijeme", options=[""] + VREMENA_TERMINA,
                               format_func=lambda v: v or "—") if ima_status else ""
        duljina = c3.selectbox("Trajanje (min)", options=INSTRUKCIJE_TRAJANJA, index=1)
        # 2.12.2026.: upozorenje na dupli upis. U obrascu se vrijednosti osvježe tek klikom na
        # „Spremi", pa se upozorenje (i kvačica potvrde) pojavi nakon prvog klika za taj datum.
        dupli = dupli_termini(df_instr, nastavnik, uid, datum, vrijeme)
        potvrda_dupli = False
        if not dupli.empty:
            st.warning(poruka_duplikata(dupli))
            potvrda_dupli = st.checkbox("Da, ovo je drugi, zaseban sat — svjesno ga upisujem",
                                        key=f"dupli_ok_{st.session_state.get('pp_forma_n', 0)}")
        c4, c5 = st.columns(2)
        predmet = c4.selectbox("Predmet", options=INSTRUKCIJE_PREDMETI,
                               index=INSTRUKCIJE_PREDMETI.index(zadani_predmet) if zadani_predmet in INSTRUKCIJE_PREDMETI else 0)
        stupanj = c5.selectbox("Stupanj školovanja", options=STUPNJEVI_SKOLOVANJA_INSTR, index=1)
        c6, c7 = st.columns([3, 1])
        oblik = c6.radio("Oblik", options=INSTRUKCIJE_OBLICI, horizontal=True)
        broj = c7.number_input("U grupi", min_value=1, max_value=10, value=1,
                               help="Broj učenika — samo kad je oblik Grupa.")
        # 21.10.2026. (Cakijev zahtjev): oblik plaćanja je OBAVEZAN — bez njega se sat ne sprema.
        placanje = st.radio("Plaćanje (obavezno)", PLACANJE_OPCIJE, horizontal=True,
                            index=None, key="instr_placanje",
                            help="💵 Gotovina = učenik/roditelj je platio tebi na satu. "
                                 "❌ Nije plaćeno = sat ide na obračun (ponuda/račun).")
        if not smije_gotovinu:
            st.caption("ℹ️ Ovlaštenje za naplatu gotovinom dodjeljuje admin. Ako označiš 💵 Gotovina, "
                       "sat ide adminu na potvrdu i do tada se vodi kao neplaćen.")
        nap_jav = st.text_area("📒 Bilješka sa sata — što se radilo, domaća zadaća (vidi i roditelj)")
        nap_int = st.text_area("Napomena interna (vidite samo vi i admin)")
        teme_n, ocjena_n, zadaca_n = _polja_sata("novi", predmet, stupanj)
        if st.form_submit_button("💾 Spremi termin", type="primary"):
            danas = sada_zagreb().date()
            if status not in ("Zakazan", "Otkazan na vrijeme") and datum > danas:
                st.error("Budući termin može biti samo 📅 Zakazan.")
            elif status == "Zakazan" and datum < danas:
                st.error("Zakazan termin mora biti danas ili kasnije.")
            elif datum < danas - timedelta(days=ROK_PROFESOR_DANA):
                st.error(f"Termin se može upisati najviše {ROK_PROFESOR_DANA} dana unatrag — za stariji se javite adminu.")
            elif placanje is None and status not in _sat.STATUSI_BEZ_SATA:
                # 21.10.2026.: provjera plaćanja ide POSLIJE provjera datuma/statusa, da profesor
                # prvo vidi konkretniju grešku (npr. "budući termin može biti samo Zakazan").
                st.error("Označi oblik plaćanja (💵 Gotovina ili ❌ Nije plaćeno) — bez toga se sat "
                         "ne može spremiti.")
            elif not dupli.empty and not potvrda_dupli:
                st.error("Termin NIJE spremljen: taj dan već postoji termin s ovim učenikom (upozorenje gore). "
                         "Ako je to drugi, zaseban sat, označi kvačicu potvrde i spremi ponovno.")
            else:
                novi_id = dodaj_instrukciju_termin(
                    sheet, ucenik_id=uid, ime_djeteta=ime, nastavnik=nastavnik, datum=str(datum),
                    duljina_min=duljina, oblik=oblik, broj_ucenika_u_grupi=broj if oblik == "Grupa" else None,
                    placeno_oznaka_prof=_oznaka_placanja(placanje, smije_gotovinu),
                    napomena_interna=_napomena_s_gotovinom(nap_int, placanje, smije_gotovinu),
                    napomena_javna=nap_jav, predmet=predmet, stupanj_skolovanja=stupanj,
                    status_termina=status, vrijeme=vrijeme)
                if status not in _sat.STATUSI_BEZ_SATA and (teme_n or ocjena_n or zadaca_n):
                    try:
                        _sat.spremi_sat(sheet, novi_id, teme_n, ocjena_n, zadaca_n, nastavnik=nastavnik)
                    except ValueError as e:
                        _poruka("warning", f"Termin je spremljen, ali teme/zadaća nisu: {e}")
                _poruka("success", f"Termin spremljen: {ime}, {datum.strftime('%d.%m.%Y.')} ({status}).")
                st.session_state["pp_forma_n"] = st.session_state.get("pp_forma_n", 0) + 1
                st.session_state.pop("instr_placanje", None)
                st.cache_data.clear()
                st.rerun()



def _ugovoreni_termini(sheet, nastavnik, smije_gotovinu, moji_t):
    """📅 Ugovoreni (zakazani) termini — „Što je bilo?” jednim klikom."""
    zakazani = moji_t[moji_t["status_termina"] == "Zakazan"].sort_values("datum")
    if not zakazani.empty:
        st.markdown(f"#### 📅 Ugovoreni termini ({len(zakazani)})")
        danas = sada_zagreb().date()
        for _, t in zakazani.iterrows():
            with st.container(border=True):
                st.markdown(f"**{_dan_datum(t['datum'])} {t.get('vrijeme', '')}** · {t['ime_djeteta']} · "
                            f"{t.get('predmet', '')} · {t['duljina_min']} min")
                proslo = str(t["datum"])[:10] <= str(danas)
                opcije_st = ["Održan", "Otkazan na vrijeme", "Otkazan kasno", "Nije došao"] if proslo \
                    else ["Otkazan na vrijeme"]
                k1 = k2 = st.container()   # 3.11.: jedno ispod drugog — stane i u uski stupac
                novi = k1.selectbox("Što je bilo?", opcije_st, format_func=OZNAKE_STATUSA_TERMINA.get,
                                    key=f"zak_st_{t['termin_id']}")
                bilj = k2.text_input("📒 Bilješka sa sata (vidi roditelj)", key=f"zak_b_{t['termin_id']}") \
                    if novi == "Održan" else None
                # 21.10.2026.: i kod zakazanog termina plaćanje je obavezno kad sat postaje održan.
                pl = st.radio("Plaćanje (obavezno)", PLACANJE_OPCIJE, horizontal=True, index=None,
                              key=f"zak_pl_{t['termin_id']}") if novi == "Održan" else None
                b1, b2 = st.columns(2)
                # 2.12.2026. (Cakijev zahtjev, varijanta B): krivo upisan zakazani termin profesor
                # briše odmah, bez roka od 24 h — zakazani termin se ne naplaćuje.
                if smije_obrisati_termin(t, nastavnik)[0]:
                    with b2.popover("🗑️ Obriši (krivo upisan)"):
                        st.caption("Termin se briše trajno. Koristi samo kad je krivo ili dvaput upisan — "
                                   "ako je sat otkazan, odaberi to u „Što je bilo?”.")
                        if st.button("Da, obriši", key=f"zak_del_{t['termin_id']}", type="primary"):
                            try:
                                obrisi_termin_instrukcija(sheet, t["termin_id"], nastavnik=nastavnik)
                                _poruka("success", f"Obrisan zakazani termin: {t['ime_djeteta']}, "
                                                   f"{_dan_datum(t['datum'])}.")
                            except ValueError as e:
                                _poruka("error", str(e))
                            st.cache_data.clear()
                            st.rerun()
                if b1.button("💾 Spremi", key=f"zak_s_{t['termin_id']}"):
                    if novi == "Održan" and pl is None:
                        _poruka("error", "Označi oblik plaćanja (💵 Gotovina ili ❌ Nije plaćeno).")
                    else:
                        try:
                            promijeni_status_termina(
                                sheet, t["termin_id"], novi, biljeska=bilj, nastavnik=nastavnik,
                                placanje=_oznaka_placanja(pl, smije_gotovinu) if pl else None)
                            if pl == PLACANJE_GOTOVINA and not smije_gotovinu:
                                _sat_napomena_gotovina(sheet, t["termin_id"], nastavnik)
                            _poruka("success", f"{t['ime_djeteta']}: {OZNAKE_STATUSA_TERMINA[novi]}.")
                        except ValueError as e:
                            _poruka("error", str(e))
                    st.cache_data.clear()
                    st.rerun()



def _pregled_termina(sheet, nastavnik, smije_gotovinu, df_instr, ima_status, uid=None, dio="sve"):
    """Ugovoreni termini (Što je bilo?), tablica, bilješke, ispravak, gotovina — za sve ili za jednog učenika."""
    if df_instr.empty or "nastavnik" not in df_instr.columns:
        st.info("Još nema evidentiranih termina.")
        return
    moji_t = df_instr[df_instr["nastavnik"] == nastavnik].sort_values("datum", ascending=False)
    if uid is not None:
        moji_t = moji_t[moji_t["ucenik_id"].astype(str) == str(uid)]
    if moji_t.empty:
        st.info("Nemate još evidentiranih termina." if uid is None else "Još nema termina s ovim učenikom.")
        return

    if dio != "ostalo" and ima_status:
        _ugovoreni_termini(sheet, nastavnik, smije_gotovinu, moji_t)
    if dio == "ugovoreno":
        return

    st.markdown("#### Održani i svi upisani termini" if uid is None else "#### Termini s ovim učenikom")
    placeno = (moji_t.get("placeno_oznaka_prof", "") == PLACENO_GOTOVINOM) | (moji_t.get("uplata_potvrdjena_admin", "") == "Da")
    tablica = pd.DataFrame({
        "Datum": [str(v)[:10] for v in moji_t["datum"]],
        "Učenik": moji_t["ime_djeteta"],
        "Predmet": moji_t["predmet"] if "predmet" in moji_t.columns else "",
        "Min": moji_t["duljina_min"],
        "Oblik": moji_t["oblik"],
        "Plaćeno": ["✅" if x else "" for x in placeno],
        "📒 Bilješka sa sata": moji_t.get("napomena_javna", ""),
        "Napomena": moji_t.get("napomena_interna", ""),
    })
    if "teme" in moji_t.columns:
        tablica["📚 Teme"] = [str(v).replace(" ; ", ", ") for v in moji_t["teme"]]
    if "ocjena_sata" in moji_t.columns:
        tablica["Ocjena"] = moji_t["ocjena_sata"]
    if "zadaca_zadana" in moji_t.columns:
        tablica["📝 Zadaća"] = ["" if str(z) != "Da" else _sat.ZADACA_OZNAKE.get(str(n or ""), "")
                               for z, n in zip(moji_t["zadaca_zadana"],
                                               moji_t["zadaca_napravljena"] if "zadaca_napravljena" in moji_t.columns
                                               else [""] * len(moji_t))]
    if ima_status:
        tablica.insert(1, "Termin", [OZNAKE_STATUSA_TERMINA.get(str(v or "Održan"), str(v)).split(" (")[0]
                                     for v in moji_t["status_termina"]])
    st.dataframe(tablica, hide_index=True, width="stretch")

    danas = sada_zagreb().date()
    za_uredit = moji_t[moji_t["datum"].astype(str).str[:10] >= str(danas - timedelta(days=ROK_PROFESOR_DANA))]
    if ima_status:
        za_uredit = za_uredit[za_uredit["status_termina"] != "Zakazan"]
    if not za_uredit.empty:
        with st.expander(f"📒 Uredi bilješku sa sata (zadnjih {ROK_PROFESOR_DANA} dana)"):
            opcije_t = {f"{str(t['datum'])[:10]} · {t['ime_djeteta']} · {t.get('predmet', '')}": t
                        for _, t in za_uredit.iterrows()}
            t = opcije_t[st.selectbox("Termin", list(opcije_t), key="bilj_termin")]
            jav = st.text_area("📒 Bilješka sa sata (vidi i roditelj)", value=str(t.get("napomena_javna", "") or ""),
                               key=f"bilj_j_{t['termin_id']}")
            inte = st.text_area("Napomena interna", value=str(t.get("napomena_interna", "") or ""),
                                key=f"bilj_i_{t['termin_id']}")
            teme_e, ocjena_e, zadaca_e = _polja_sata(
                f"bilj_{t['termin_id']}", str(t.get("predmet", "") or ""), str(t.get("stupanj_skolovanja", "") or ""),
                teme0=_sat.teme_iz_teksta(t.get("teme", "")), ocjena0=str(t.get("ocjena_sata", "") or ""),
                zadaca0=str(t.get("zadaca_zadana", "") or "") == "Da")
            _blok_zadaca_na_cekanju(sheet, nastavnik, t["ucenik_id"], f"bilj_{t['termin_id']}", df_instr)
            if st.button("💾 Spremi bilješku", key=f"bilj_s_{t['termin_id']}"):
                try:
                    uredi_biljesku_sata(sheet, t["termin_id"], jav, inte, nastavnik=nastavnik, rok_dana=ROK_PROFESOR_DANA)
                    _sat.spremi_sat(sheet, t["termin_id"], teme_e, ocjena_e, zadaca_e, nastavnik=nastavnik,
                                    rok_dana=ROK_PROFESOR_DANA)
                    _poruka("success", "Bilješka spremljena.")
                except ValueError as e:
                    _poruka("error", str(e))
                st.cache_data.clear()
                st.rerun()

    _blok_ispravak_termina(sheet, nastavnik, moji_t, ima_status)

    if smije_gotovinu and "status_obracuna" in moji_t.columns:
        otvoreni = moji_t[~placeno & moji_t["status_obracuna"].fillna("").isin(STATUSI_ZA_OBRACUN)].head(20)
        if not otvoreni.empty:
            with st.expander(f"💵 Evidentiraj naplatu gotovinom ({len(otvoreni)} neplaćenih)"):
                for _, t in otvoreni.iterrows():
                    c1, c2 = st.columns([3, 1])
                    c1.write(f"{str(t['datum'])[:10]} · {t['ime_djeteta']} · {t.get('predmet', '')} · {t['duljina_min']} min")
                    if c2.button("💵 Naplaćeno", key=f"got_{t['termin_id']}"):
                        try:
                            oznaci_naplatu_gotovinom(sheet, int(t["_row"]), nastavnik)
                            _poruka("success", f"Označeno kao plaćeno: {t['ime_djeteta']}, {str(t['datum'])[:10]}.")
                        except ValueError as e:
                            _poruka("error", str(e))
                        st.cache_data.clear()
                        st.rerun()




def _kartica_instrukcije(sheet, nastavnik, smije_gotovinu):
    """📋 Moji termini — pregled svih mojih termina. Novi termin se upisuje na kartici učenika."""
    _uputa.prikazi(st, "instrukcije")
    df_instr = _ucitaj("Instrukcije_termini")
    ima_status = "status_termina" in df_instr.columns
    with st.container(horizontal=True, vertical_alignment="center"):
        st.caption("Novi termin upisuješ na kartici učenika (👩‍🎓 Učenici → odaberi učenika → ➕ Upiši termin).")
        st.button("➕ Novi termin", key="pp_novi_termin", on_click=tema.idi_na, args=("pp", "👩‍🎓 Učenici"))
    _pregled_termina(sheet, nastavnik, smije_gotovinu, df_instr, ima_status)


# ------------------------------------------------------------------ 📄 mjesečni izvještaj

def _kartica_izvjestaj(sheet, nastavnik):
    _uputa.prikazi(st, "izvjestaj")
    danas = sada_zagreb().date()
    mjeseci = []
    g, m = danas.year, danas.month
    for _ in range(6):
        mjeseci.append((g, m))
        g, m = (g, m - 1) if m > 1 else (g - 1, 12)
    # zadano: prošli mjesec (izvještaj se šalje nakon završetka mjeseca)
    g, m = st.selectbox("Mjesec", mjeseci, index=1, format_func=lambda x: f"{MJESECI_HR[x[1] - 1]} {x[0]}.")
    df_hon = _ucitaj(HONORARI_TAB)
    izv = izvjestaj_instruktora(_ucitaj("Instrukcije_termini"), _ucitaj("Termini"), _ucitaj("Grupe"), nastavnik, g, m,
                                df_hon if not df_hon.empty else None)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📝 Instrukcije", izv["broj_instrukcija"])
    c2.metric("⏱️ Sati instrukcija", f"{izv['sati_instrukcija']:g}")
    c3.metric("👥 Grupni termini", izv["broj_grupnih_termina"])
    if izv.get("honorar_ukupno_centi") is not None:
        c4.metric("💰 Moj honorar", f"{centi_u_tekst(izv['honorar_ukupno_centi'])} €",
                  help="Po pravilima koja je postavio admin. Konačan iznos potvrđuje admin."
                  + (f" {izv['honorar_bez_pravila']} termina još nema iznos — upisuje admin." if izv.get("honorar_bez_pravila") else ""))
    if not izv["instrukcije"].empty:
        st.dataframe(izv["instrukcije"], hide_index=True, width="stretch")
    if not izv["grupni"].empty:
        st.dataframe(izv["grupni"], hide_index=True, width="stretch")

    df_izv = load_izvjestaji(sheet)
    postojeci = df_izv[(df_izv["nastavnik"] == nastavnik) & (df_izv["mjesec"].astype(str) == izv["mjesec"])] \
        if not df_izv.empty else df_izv
    if not postojeci.empty:
        r = postojeci.iloc[0]
        tekst = f"Status izvještaja: **{r['status']}** (poslano {r['poslano']})"
        if str(r.get("napomena_admin", "") or "").strip():
            tekst += f" — napomena admina: *{r['napomena_admin']}*"
        (st.warning if r["status"] == "Vraćeno na ispravak" else st.info)(tekst)

    if st.button("📤 Pošalji adminu na provjeru", type="primary"):
        try:
            posalji_izvjestaj_instruktora(sheet, izv)
            _poruka("success", "Izvještaj je poslan — admin ga vidi u panelu za provjeru.")
        except ValueError as e:
            _poruka("error", str(e))
        st.cache_data.clear()
        st.rerun()




# ------------------------------------------------------------------ 📥 novi upiti (13.10.2026.)

def _upiti_otvoreni() -> list:
    return _upiti.otvoreni_upiti(_ucitaj("Prijave"), _ucitaj(DODJELE_TAB), sada_zagreb().date(), SEZONA)


def _broj_neodgovorenih_upita(nastavnik) -> int:
    """Za oznaku na kartici i na 🏠 Danas; greška (npr. tab još ne postoji) nikad ne ruši portal."""
    try:
        return _upiti.broj_neodgovorenih(_upiti_otvoreni(), _ucitaj(_upiti.UPITI_TAB), nastavnik,
                                         predmeti_nastavnika(_ucitaj("Nastavnici"), nastavnik))
    except Exception:
        return 0


def _kartica_upiti(sheet, nastavnik):
    _uputa.prikazi(st, "upiti")
    st.caption("Novi upiti za instrukcije. Ime i kontakt obitelji ne vide se dok vam admin ne dodijeli učenika. "
               "**Preuzimam** = zainteresirani ste i imate termin; više kolega može preuzeti isti upit, a odluku "
               "donosi admin. Do dodjele **ne kontaktirajte** obitelj.")
    df_n_upiti = _ucitaj("Nastavnici")
    predmeti_prof = predmeti_nastavnika(df_n_upiti, nastavnik)
    samo_moji = st.toggle("Samo upiti za moje predmete", value=True, key="upiti_samo_moji") if predmeti_prof else False
    # 21.10.2026.: admin (Caki/Neira) vidi i ime učenika — u admin sučelju ga ionako vidi.
    je_admin_u = je_admin_nastavnik(df_n_upiti, nastavnik)
    upiti = _upiti.upiti_za_profesora(_upiti_otvoreni(), _ucitaj(_upiti.UPITI_TAB), nastavnik, predmeti_prof,
                                      samo_moji, puni_podaci=je_admin_u)
    if not upiti:
        st.success("Trenutno nema otvorenih upita. 👍")
        return
    for u in upiti:
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 4, 3], gap="medium")
            # 21.10.2026.: prije je pisalo samo "Matematika · Srednja škola" pa su svi upiti izgledali
            # isto. Sada: tko (admin) ili oznaka upita, predmet, razred, škola, program i starost.
            naslov_u = (u.get("ime_djeteta") or "").strip() or f"Upit {u.get('oznaka', '')}".strip()
            razina_u = " · ".join(x for x in [u.get("razred", ""), u["stupanj"]] if x)
            c1.markdown(f"**{naslov_u}**" + (f" · {razina_u}" if razina_u else ""))
            c1.markdown(f"📚 **{u['predmet'] or '—'}**" + (f" · {u['oblik']}" if u["oblik"] else ""))
            if u.get("skola"):
                c1.caption(f"🏫 {u['skola']}")
            if u.get("programi"):
                c1.caption("🎓 " + " · ".join(u["programi"]))
            c1.caption(" · ".join(x for x in [f"prije {u['dana']} dana" if u["dana"] is not None else "",
                                              u.get("oznaka", "") if u.get("ime_djeteta") else ""] if x))
            nap = c2.text_input("Kad vam odgovara (nije obavezno)", value=u["moja_napomena"],
                                key=f"upit_nap_{u['redak_id']}", placeholder="npr. ponedjeljkom i srijedom poslije 17 h",
                                max_chars=200)
            if u["moj_odgovor"] == _upiti.ODGOVOR_PREUZIMAM:
                c3.success("🙋 Preuzeli ste — čeka odluku admina")
            elif u["moj_odgovor"] == _upiti.ODGOVOR_NE_MOGU:
                c3.info("🚫 Javili ste da ne možete")
            b1, b2 = c3.columns(2)
            for gumb, odgovor, tekst, tip in ((b1, _upiti.ODGOVOR_PREUZIMAM, "🙋 Preuzimam", "primary"),
                                              (b2, _upiti.ODGOVOR_NE_MOGU, "🚫 Ne mogu", "secondary")):
                if gumb.button(tekst, key=f"upit_{odgovor}_{u['redak_id']}",
                               type=tip if u["moj_odgovor"] != odgovor else "secondary",
                               disabled=u["moj_odgovor"] == odgovor and nap == u["moja_napomena"]):
                    try:
                        _upiti.postavi_odgovor(sheet, u, nastavnik, odgovor, nap)
                        _poruka("success", f"Spremljeno: {odgovor} — {u['predmet']}.")
                    except ValueError as e:
                        _poruka("error", str(e))
                    st.cache_data.clear()
                    st.rerun()


# ------------------------------------------------------------------ 🗓️ dostupnost (13.10.2026.)

def _kartica_dostupnost(sheet, nastavnik):
    """Tjedna dostupnost za NOVE instrukcije. Služi adminu da zna kome može dodijeliti novog učenika; ništa se ne šalje."""
    _uputa.prikazi(st, "dostupnost")
    trenutna = _dost.dostupnost_profesora(_ucitaj(_dost.DOSTUPNOST_TAB), nastavnik)
    st.caption("Označite dane i vrijeme kad biste mogli preuzeti **nove** instrukcije (do dva okvira dnevno). "
               "Admin to vidi kad dodjeljuje nove učenike. Postojeće termine ovo ne mijenja.")
    if not trenutna["prozori"] and not trenutna["pauza"]:
        st.info("Još niste unijeli dostupnost.")
    elif _dost.zastarjelo(trenutna):
        st.warning(f"Dostupnost je zadnji put ažurirana {trenutna['azurirano'][:10] or 'davno'} — provjerite je li još točna "
                   "pa kliknite Spremi.")
    else:
        st.success("Spremljeno: " + _dost.sazetak(trenutna) + f"  ·  ažurirano {trenutna['azurirano'][:16]}")

    g1, g2 = st.columns([2, 3], gap="large")
    pauza = g1.toggle("⏸️ Trenutno ne primam nove učenike", value=trenutna["pauza"], key="dost_pauza")
    napomena = g2.text_input("Napomena za admina (nije obavezno)", value=trenutna["napomena"], key="dost_nap",
                             placeholder="npr. do kraja studenog samo online", max_chars=300)

    po_danu = {d: [p for p in trenutna["prozori"] if p["dan"] == d] for d in DANI_U_TJEDNU}
    h = st.columns([2, 1.2, 1.2, 1.2, 1.2, 1.6])
    for kol, naslov in zip(h, ["Dan", "Od", "Do", "Drugi okvir od", "do", "Oblik"]):
        kol.caption(naslov)

    def _idx(opcije, vrijednost, zadano):
        return opcije.index(vrijednost) if vrijednost in opcije else opcije.index(zadano)

    redovi, greske = [], []
    vrijeme_opcije = _dost.VREMENA
    drugi_opcije = ["—"] + _dost.VREMENA
    for dan in DANI_U_TJEDNU:
        p = po_danu[dan]
        c = st.columns([2, 1.2, 1.2, 1.2, 1.2, 1.6])
        on = c[0].toggle(dan, value=bool(p), key=f"dost_{dan}_on", disabled=pauza)
        od1 = c[1].selectbox("od", vrijeme_opcije, index=_idx(vrijeme_opcije, p[0]["od"] if p else "", "16:00"),
                             key=f"dost_{dan}_od1", disabled=pauza or not on, label_visibility="collapsed")
        do1 = c[2].selectbox("do", vrijeme_opcije, index=_idx(vrijeme_opcije, p[0]["do"] if p else "", "20:00"),
                             key=f"dost_{dan}_do1", disabled=pauza or not on, label_visibility="collapsed")
        od2 = c[3].selectbox("od2", drugi_opcije, index=_idx(drugi_opcije, p[1]["od"] if len(p) > 1 else "—", "—"),
                             key=f"dost_{dan}_od2", disabled=pauza or not on, label_visibility="collapsed")
        do2 = c[4].selectbox("do2", drugi_opcije, index=_idx(drugi_opcije, p[1]["do"] if len(p) > 1 else "—", "—"),
                             key=f"dost_{dan}_do2", disabled=pauza or not on, label_visibility="collapsed")
        oblik = c[5].selectbox("oblik", _dost.OBLICI, index=_idx(_dost.OBLICI, p[0]["oblik"] if p else "", "Oboje"),
                               key=f"dost_{dan}_oblik", disabled=pauza or not on, label_visibility="collapsed")
        if on and not pauza:
            redovi.append({"dan": dan, "od": od1, "do": do1, "oblik": oblik})
            if (od2 == "—") != (do2 == "—"):
                greske.append(f"{dan}: za drugi okvir odaberite i početak i kraj (ili oboje ostavite na —).")
            elif od2 != "—":
                redovi.append({"dan": dan, "od": od2, "do": do2, "oblik": oblik})

    try:
        razdoblja, praznici = _razdoblja_i_praznici()
        blokovi = _danas.moji_blokovi(_ucitaj("Grupe"), _ucitaj(naziv_taba_rasporeda_mature(SEZONA)),
                                      razdoblja, praznici, nastavnik,
                                      _ucitaj(BLOKOVI_TAB))
        for w in _dost.preklapanja_s_grupama(redovi, blokovi):
            st.warning("⚠ " + w)
    except Exception:
        pass
    for g in greske:
        st.error(g)

    if st.button("💾 Spremi dostupnost", type="primary", key="dost_spremi", disabled=bool(greske)):
        try:
            n = _dost.spremi_dostupnost(sheet, nastavnik, redovi, pauza=pauza, napomena=napomena)
            _poruka("success", "Dostupnost spremljena: " + ("ne primate nove učenike." if pauza else f"{n} okvir(a) u tjednu."))
        except ValueError as e:
            _poruka("error", str(e))
        st.cache_data.clear()
        st.rerun()

# ------------------------------------------------------------------ 🏠 danas (12.10.2026.)

def _kartica_danas(nastavnik, tip: str = "instrukcije"):
    """Početni pregled: što je danas, što čeka upis i do kada, status izvještaja. Samo čitanje."""
    _uputa.prikazi(st, "danas")
    danas = sada_zagreb().date()
    razdoblja, praznici = _razdoblja_i_praznici()
    blokovi = _danas.moji_blokovi(_ucitaj("Grupe"), _ucitaj(naziv_taba_rasporeda_mature(SEZONA)),
                                  razdoblja, praznici, nastavnik, _ucitaj(BLOKOVI_TAB))
    df_termini = _ucitaj("Termini")
    sati = _danas.danasnji_sati(blokovi, df_termini, danas, praznici)
    kasne = _danas.nezabiljezeni_sati(blokovi, df_termini, danas, praznici)
    instr = _danas.pregled_instrukcija(_ucitaj("Instrukcije_termini"), nastavnik, danas)
    izv = _danas.status_izvjestaja(_ucitaj(IZVJESTAJI_TAB), nastavnik, danas)

    hitno = [k for k in kasne if k["preostalo_dana"] <= 3]
    m1, m2, m3, m4 = st.columns(4)
    if tip == "grupe":           # 4.11.2026.: profesor koji pretežno drži grupe — grupe prve
        m1.metric("👥 Grupni sati danas", len(sati))
        m2.metric("📝 Instrukcije danas", len(instr["danas"]))
    else:                        # profesor koji pretežno drži instrukcije — instrukcije prve
        m1.metric("📝 Instrukcije danas", len(instr["danas"]))
        m2.metric("👥 Grupni sati danas", len(sati))
    m3.metric("⏳ Čeka upis", len(kasne) + len(instr["cekaju_status"]),
              help="Grupni sati bez zabilježenih dolazaka + instrukcije koje su još 'Zakazan', a datum je prošao.")
    m4.metric("🚨 Rok ističe za ≤ 3 dana", len(hitno),
              help=f"Sat se može upisati najviše {ROK_PROFESOR_DANA} dana unatrag, nakon toga ga upisuje admin.")

    if praznici.get(danas):
        st.info(f"Danas je praznik: {praznici[danas]}.")
    n_upita = _broj_neodgovorenih_upita(nastavnik)
    if n_upita:
        st.info(f"📥 Novih upita za instrukcije koje još niste odgovorili: **{n_upita}** — otvorite karticu 📥 Novi upiti.")
    try:
        if _dost.zastarjelo(_dost.dostupnost_profesora(_ucitaj(_dost.DOSTUPNOST_TAB), nastavnik)):
            st.info("🗓️ Dostupnost za nove instrukcije nije unesena ili je stara — ažurirajte je u kartici 🗓️ Dostupnost.")
    except Exception:
        pass

    # 21.10.2026.: ✍️ podsjetnik na osvrt roditelju — bez njega profesor ne otvara karticu sam.
    try:
        cekaju_o = _osvrt.cekaju_osvrt(_poruke_osvrta(), _moji_ucenici(nastavnik),
                                       _ucitaj("Instrukcije_termini"), danas)
    except Exception:                                   # noqa: BLE001 — podsjetnik ne smije rušiti 🏠 Danas
        cekaju_o = []
    if cekaju_o:
        imena_o = ", ".join(x["ime_djeteta"] for x in cekaju_o[:4]) + (" …" if len(cekaju_o) > 4 else "")
        st.info(f"✍️ **Osvrt roditelju čeka {len(cekaju_o)} učenika** — {imena_o}. "
                "Otvori **👩‍🎓 Učenici → učenik → ✍️ Napiši roditelju** (jednom u 4 tjedna po učeniku).")

    lijevo, desno = st.columns(2, gap="large")
    with lijevo:
        st.markdown("#### 📅 Danas")
        if not sati and not instr["danas"]:
            st.caption("Danas nemate upisanih grupnih sati ni instrukcija.")
        def _grupni():
            for b in sati:
                oznaka = "✅ zabilježeno" if b["zabiljezen"] else "⬜ još nije zabilježeno"
                st.markdown(f"**{b['vrijeme']}** · {b['izvor']} · {b['naziv']} · uč. {b['ucionica']} — {oznaka}")

        def _instr():
            for r in instr["danas"]:
                st.markdown(f"**📝 Instrukcije** · {r['ucenik']} · {r['predmet'] or '—'} · {r['min']} min · "
                            f"{OZNAKE_STATUSA_TERMINA.get(r['status'], r['status'])}")
        for dio in ((_grupni, _instr) if tip == "grupe" else (_instr, _grupni)):
            dio()
        if instr["nadolazece"]:
            st.markdown("#### 🔜 Idućih 7 dana — zakazane instrukcije")
            for r in instr["nadolazece"]:
                st.markdown(f"{r['d']:%d.%m.} ({DANI_U_TJEDNU[r['d'].weekday()][:3]}) · {r['ucenik']} · "
                            f"{r['predmet'] or '—'} · {r['min']} min")
    with desno:
        st.markdown("#### ⏳ Čeka upis")
        if not kasne and not instr["cekaju_status"]:
            st.success("Sve je zabilježeno. 👍")
        if kasne:
            tablica = pd.DataFrame({
                "Sat": [f"{k['datum']:%d.%m.} {DANI_U_TJEDNU[k['datum'].weekday()][:3]} {k['vrijeme']}" for k in kasne],
                "Grupa": [f"{k['naziv']} (uč. {k['ucionica']})" for k in kasne],
                "Kartica": ["🎓 Matura" if k["izvor"] == "Matura" else "👥 Grupe" for k in kasne],
                "Zadnji dan za upis": [f"{k['zadnji_dan']:%d.%m.}" + (" 🚨" if k["preostalo_dana"] <= 3 else "")
                                       for k in kasne],
            })
            st.dataframe(tablica, hide_index=True, width="stretch")
        if instr["cekaju_status"]:
            st.markdown("**Instrukcije bez konačnog statusa** (označite Održan / Otkazan na kartici učenika ili u 📋 Moji termini):")
            st.dataframe(pd.DataFrame({
                "Datum": [f"{r['d']:%d.%m.}" for r in instr["cekaju_status"]],
                "Učenik": [r["ucenik"] for r in instr["cekaju_status"]],
                "Predmet": [r["predmet"] for r in instr["cekaju_status"]],
                "Trajanje (min)": [r["min"] for r in instr["cekaju_status"]],
            }), hide_index=True, width="stretch")

    st.markdown("#### 📄 Mjesečni izvještaj")
    g, m = _danas.prosli_mjesec(danas)
    opis = f"{MJESECI_HR[m - 1]} {g}.: **{izv['status']}**"
    if izv["napomena_admin"]:
        opis += f" — napomena admina: *{izv['napomena_admin']}*"
    (st.warning if izv["status"] in ("Nije poslan", "Vraćeno na ispravak") else st.info)(opis)

# ------------------------------------------------------------------ portal

@st.cache_data(ttl=300)
def _razdoblja_i_praznici():
    sheet = _init_sheet()
    return ucitaj_razdoblja(sheet), ucitaj_praznike(sheet)


def _kartica_blokovi(sheet, nastavnik):
    """🧩 Blokovi — višepredmetni termini (npr. PRELOG: BIO/FIZ/KEM).

    6.12.2026. (PRELOG 2027): profesor SAM uzima prazno mjesto (datum × blok od 90 min) i bira predmet koji
    drži. Grupa ima zadani popis datuma (izmjenične nedjelje, admin → 📆 Datumi termina). Aplikacija pazi na
    kvotu predmeta u grupi i da profesor nije u isto vrijeme u drugoj grupi (pipeline: provjera_preuzimanja).
    Mjesto koje je admin unaprijed odredio za neki predmet nudi se samo s tim predmetom.
    Uzeti blok čini grupu "mojom" u ✅ Dolasci i kad nisam njezin redovni nastavnik (kao i prije)."""
    st.caption("Termini s više predmeta (PRELOG: BIO, KEM, FIZ). Odaberite prazno mjesto i predmet koji držite — "
               "aplikacija pazi da predmet ne prijeđe svoju kvotu i da niste u dvije grupe u isto vrijeme. "
               "Uzeti blok se pojavi u ✅ Dolasci i 🏠 Danas.")
    df_b = _ucitaj(BLOKOVI_TAB)
    df_g = _ucitaj("Grupe")
    razdoblja, _praznici = _razdoblja_i_praznici()
    predmeti_prof = {str(x).strip().upper() for x in predmeti_nastavnika(_ucitaj("Nastavnici"), nastavnik)}
    danas = sada_zagreb().date()
    grupe = {str(g["grupa_id"]): g for _, g in df_g.iterrows()} if df_g is not None and not df_g.empty else {}

    def _naziv_grupe(gid):
        g = grupe.get(gid, {})
        uc = naziv_ucionice_centra(oznaka_ucionice(g.get("ucionica", ""))) if len(g) else ""
        return (f"{g.get('program', gid)} · {g.get('dan', '')} {g.get('vrijeme', '')}" + (f" · {uc}" if uc else "")
                if len(g) else gid)

    # ---- moji blokovi
    moji = [b for b in blokovi_nastavnika(df_b, nastavnik) if b["datum"] and b["datum"] >= danas]
    st.markdown(f"#### ⭐ Moji blokovi ({len(moji)})")
    if not moji:
        st.caption("Nemate uzetih blokova koji tek dolaze.")
    for b in moji:
        c1, c2 = st.columns([4, 1])
        c1.markdown(f"**{b['datum']:%d.%m.%Y.}** ({DANI_U_TJEDNU[b['datum'].weekday()][:3]}) · {b['vrijeme']} · "
                    f"**{b['predmet']}** · {_naziv_grupe(b['grupa_id'])}")
        if c2.button("↩️ Vrati", key=f"blok_vrati_{b['blok_id']}",
                     help="Mjesto i kvota predmeta postaju opet slobodni — dogovorite zamjenu s kolegom."):
            try:
                vrati_mjesto(sheet, b["blok_id"], nastavnik)
                _poruka("success", f"Vratili ste blok {b['datum']:%d.%m.} {b['vrijeme']}.")
            except ValueError as e:
                _poruka("warning", str(e))
            st.cache_data.clear()
            st.rerun()

    # ---- grupe s blokovima
    aktivne = [g for g in grupe.values() if str(g.get("aktivna", "")).strip().lower() == "da"
               and program_ima_blokove(g.get("program"))]
    if not aktivne:
        st.info("Trenutno nema aktivnih grupa s više predmeta.")
        return
    st.markdown("#### 🗓️ Raspored po grupama")
    for g in sorted(aktivne, key=lambda x: (str(x.get("program", "")), str(x.get("vrijeme", "")),
                                            str(x.get("grupa_id", "")))):
        gid, program = str(g["grupa_id"]), str(g.get("program", "")).strip().upper()
        datumi = datumi_grupe_upisa(gid, razdoblja)
        with st.expander(f"{_naziv_grupe(gid)}" + (f" — {len(datumi)} dolazaka" if datumi else "")):
            if not datumi:
                st.caption("Admin još nije upisao datume ove grupe (📆 Datumi termina).")
                continue
            stanje = stanje_kvota(df_b, gid, program)
            kol = st.columns(max(len(stanje), 1))
            for k, (predmet, s) in zip(kol, stanje.items()):
                k.metric(predmet, f"{s['rasporedjeno']} / {s['kvota']}",
                         help=f"Uzeto {s['rasporedjeno']} od {s['kvota']} blokova (90 min).")
            mjesta = mjesta_grupe(df_b, gid, datumi, g.get("vrijeme", ""))
            if not mjesta:
                st.warning("Vrijeme grupe nije ispravno upisano (treba npr. 12:00-15:15) — javite adminu.")
                continue
            # pregled: retci = datumi, stupci = blokovi
            redovi = {}
            for m in mjesta:
                tekst = (f"{m['predmet']} · {m['nastavnik']}" if m["nastavnik"]
                         else (f"🆓 ({m['predmet']})" if m["predmet"] else "🆓"))
                redovi.setdefault(m["datum"], {})[f"{m['blok']}. {m['vrijeme']}"] = tekst
            tablica = pd.DataFrame([{"Datum": f"{d:%d.%m.%Y.}" + (" ✔" if d < danas else ""), **v}
                                    for d, v in sorted(redovi.items())])
            st.dataframe(tablica, hide_index=True, width="stretch")

            slobodna = [m for m in mjesta if not m["nastavnik"] and m["datum"] >= danas]
            ostalo = {p_: s["ostalo"] for p_, s in stanje.items()}
            moji_pred = [p_ for p_ in kvote_programa(program) if not predmeti_prof or p_ in predmeti_prof]
            if not slobodna:
                st.caption("Nema slobodnih mjesta.")
                continue
            if not moji_pred:
                st.caption("Vaši predmeti nisu u ovom programu.")
                continue
            f1, f2, f3 = st.columns([3, 1, 1])
            izbor = f1.selectbox(
                "Mjesto", slobodna, key=f"mj_{gid}",
                format_func=lambda m: f"{m['datum']:%d.%m.%Y.} · {m['blok']}. blok {m['vrijeme']}"
                                      + (f" (određeno: {m['predmet']})" if m["predmet"] else ""))
            opcije = [izbor["predmet"]] if izbor["predmet"] else [p_ for p_ in moji_pred if ostalo.get(p_, 0) > 0]
            opcije = [p_ for p_ in opcije if p_ in moji_pred]
            if not opcije:
                f2.caption("Kvote vaših predmeta su popunjene." if not izbor["predmet"]
                           else f"Mjesto je za {izbor['predmet']}.")
                continue
            predmet = f2.selectbox("Predmet", opcije, key=f"mjp_{gid}")
            f3.write("")
            if f3.button("🙋 Uzimam", key=f"mju_{gid}", type="primary"):
                try:
                    preuzmi_mjesto(sheet, gid, program, izbor["datum"], izbor["blok"], izbor["vrijeme"],
                                   predmet, nastavnik)
                    _poruka("success", f"Uzeli ste {predmet} {izbor['datum']:%d.%m.} {izbor['vrijeme']}.")
                except ValueError as e:
                    _poruka("warning", str(e))
                st.cache_data.clear()
                st.rerun()


def _slobodne_ucionice(datum, vrijeme, bez_najma=""):
    """Oznake učionica koje su u to vrijeme SLOBODNE. Zauzetu nitko ne može upisati (odluka
    18.10.2026.) — provjera ide kroz istu logiku preklapanja kao kod grupa."""
    razdoblja, praznici = _razdoblja_i_praznici()
    blokovi = [b for b in blokovi_zauzetosti(_ucitaj("Grupe"),
                                             _ucitaj(naziv_taba_rasporeda_mature(SEZONA)),
                                             razdoblja, praznici, _ucitaj(NAJAM_TAB))
               if not (b["izvor"] == "NAJAM" and b["id"] == bez_najma)]
    slobodne = []
    for oznaka, _naziv, _kap in UCIONICE_CENTRA:
        dan = DANI_U_TJEDNU[datum.weekday()]
        kandidat = blok_iz_unosa_grupe("", dan, vrijeme, opcija_ucionice_upisi(oznaka),
                                       "NAJAM", "", datum, 1, praznici)
        if not provjeri_grupu_upisa(kandidat, blokovi):
            slobodne.append(oznaka)
    return slobodne


def _kartica_najam(sheet, nastavnik):
    """🔑 Moji termini (18.10.2026.) — za suradnike na modelu najma (npr. Slađana). Upisuju SAMO
    svoj termin: datum, vrijeme i slobodnu učionicu. Nema učenika, dodjela, honorara ni financija
    — sustav ne vodi njihove klijente, samo zauzetost prostora i broj odrađenih termina."""
    st.caption("Upišite termin u kojem koristite učionicu. Zauzete učionice se ne mogu odabrati. "
               "Termin se vidi u pregledu zauzetosti i u kalendaru centra, pa vas nitko ne može "
               "prebukirati.")
    danas = sada_zagreb().date()
    with st.container(border=True):
        st.markdown("**➕ Novi termin**")
        n1, n2 = st.columns(2)
        n_datum = n1.date_input("Datum", value=danas, format="DD.MM.YYYY", key="naj_datum")
        n_vrijeme = n2.text_input("Vrijeme (početak-kraj, npr. 17:00-18:30)", key="naj_vrijeme")
        if n_vrijeme and je_ispravno_vrijeme(n_vrijeme):
            slobodne = _slobodne_ucionice(n_datum, n_vrijeme)
            if slobodne:
                n_uc = st.radio("Slobodne učionice", slobodne, horizontal=True, key="naj_uc",
                                format_func=lambda o: naziv_ucionice_centra(o))
                n_nap = st.text_input("Napomena (nije obavezno)", key="naj_nap")
                if st.button("💾 Upiši termin", type="primary", key="naj_upisi"):
                    try:
                        upisi_najam(sheet, nastavnik, n_datum, n_vrijeme,
                                    opcija_ucionice_upisi(n_uc), n_nap)
                        _poruka("success", f"Termin upisan: {n_datum:%d.%m.} {n_vrijeme}, "
                                           f"{naziv_ucionice_centra(n_uc)}.")
                    except ValueError as e:
                        _poruka("warning", str(e))
                    st.cache_data.clear()
                    st.rerun()
            else:
                st.warning("U to vrijeme nema slobodne učionice. Probajte drugo vrijeme ili datum.")
        elif n_vrijeme:
            st.info("Upišite vrijeme s početkom i krajem, npr. **17:00-18:30**.")

    moji = najam_termini(_ucitaj(NAJAM_TAB), nastavnik)
    nadolaze = [n for n in moji if n["datum"] >= danas]
    st.markdown(f"#### 📅 Moji termini koji dolaze ({len(nadolaze)})")
    if not nadolaze:
        st.caption("Nema upisanih termina koji tek dolaze.")
    for n in nadolaze:
        c1, c2 = st.columns([4, 1])
        c1.markdown(f"**{n['datum']:%d.%m.%Y.}** ({DANI_U_TJEDNU[n['datum'].weekday()][:3]}) · "
                    f"{n['vrijeme']} · {naziv_ucionice_centra(n['ucionica'])}"
                    + (f" · _{n['napomena']}_" if n["napomena"] else ""))
        if c2.button("Otkaži", key=f"naj_otkazi_{n['najam_id']}"):
            try:
                otkazi_najam(sheet, n["najam_id"], nastavnik)
                _poruka("success", "Termin je otkazan — učionica je slobodna.")
            except ValueError as e:
                _poruka("warning", str(e))
            st.cache_data.clear()
            st.rerun()

    sazetak = [x for x in najam_sazetak(_ucitaj(NAJAM_TAB), danas.year, danas.month)
               if x["profesor"] == nastavnik]
    if sazetak:
        st.markdown("#### 📊 Ovaj mjesec")
        st.caption(f"Održanih termina: **{sazetak[0]['termina']}** · ukupno **{sazetak[0]['sati']} h**. "
                   "Obračun naknade radi CAKI centar odvojeno.")


def _otkazivanje_termina(sheet, nastavnik, grupa_id, datum, naziv_termina=""):
    """🚫 Otkazivanje jednog datuma grupnog termina — iz portala smije profesor koji ga drži
    (odluka 18.10.2026.). Kvačica odlučuje hoće li se termin nadoknaditi na kraju serije."""
    otkazani = otkazani_po_kljucu(_ucitaj("Otkazani_termini"))
    vec = otkazani.get((str(grupa_id), datum))
    if vec:
        st.info(f"🚫 Taj termin je otkazan"
                + (f" — {vec['razlog']}" if vec["razlog"] else "")
                + (" (nadoknađuje se na kraju)" if vec["nadoknadi"] else " (bez nadoknade)")
                + (f" · otkazao: {vec['otkazao']}" if vec["otkazao"] else ""))
        return True
    with st.expander("🚫 Otkaži ovaj termin"):
        st.caption("Otkazani termin izlazi iz kalendara i učionica se oslobodi. Admin to vidi.")
        razlog = st.text_input("Razlog (vidi ga admin)", key=f"otk_razlog_{grupa_id}_{datum}")
        nadoknadi = st.checkbox("Nadoknadi na kraju (serija se produži za tjedan)", value=True,
                                key=f"otk_nad_{grupa_id}_{datum}")
        if st.button("🚫 Otkaži termin", key=f"otk_gumb_{grupa_id}_{datum}"):
            try:
                otkazi_termin(sheet, grupa_id, datum, razlog, nadoknadi, nastavnik)
                _poruka("success", f"Termin {datum:%d.%m.} je otkazan"
                                   + (" (nadoknada na kraju)." if nadoknadi else "."))
            except ValueError as e:
                _poruka("warning", str(e))
            st.cache_data.clear()
            st.rerun()
    return False


def _kartica_zauzetost():
    """Tjedni pregled zauzetosti učionica — samo "ZAUZETO", bez detalja (2.10.2026.)."""
    st.caption("Kad su učionice zauzete grupama (Matura, Upisi). **Grupe imaju prednost** — instrukcije u "
               "centru ne dogovarajte u tim terminima.")
    dan = st.date_input("Tjedan (odaberite bilo koji dan)", value=sada_zagreb().date(), format="DD.MM.YYYY",
                        key="zau_tjedan")
    pon = ponedjeljak_tjedna(dan)
    st.caption(f"Tjedan {pon:%d.%m.} – {pon + timedelta(days=6):%d.%m.%Y.}")
    razdoblja, praznici = _razdoblja_i_praznici()
    blokovi = blokovi_zauzetosti(_ucitaj("Grupe"), _ucitaj(naziv_taba_rasporeda_mature(SEZONA)),
                                 razdoblja, praznici, _ucitaj(NAJAM_TAB))
    st.markdown(html_tjedne_mreze(blokovi, pon, javno=True, praznici=praznici), unsafe_allow_html=True)


# 17.10.2026.: kalendari koje portal može prikazati. DODAVANJE NOVOG = jedan red ovdje.
# ID kalendara se nađe u Google kalendaru: Postavke (⚙) → odaberi kalendar u lijevom stupcu →
# odjeljak "Integriraj kalendar" → polje "ID kalendara". Prvi u popisu je zadani prikaz.
KALENDARI_PORTALA = [
    ("🏫 Administracija CAKI centar", "c_classroom6d7434b5@group.calendar.google.com"),
]
KALENDAR_PRAZNICI_ID = "hr.croatian.official#holiday@group.v.calendar.google.com"


def _kalendar_url(kalendar_id: str, nacin: str = "WEEK") -> str:
    """Ugradni (embed) URL jednog kalendara + hrvatski praznici kao sloj preko njega.

    ⚠️ 20.10.2026. — ISPRAVAK Googleove greške „400. To je pogreška.”: `embed?src=` prima OBIČAN
    ID kalendara, samo percent-kodiran (`@` → %40, `#` → %23). Base64 (koji je ovdje bio) koristi
    se isključivo u starom obliku `calendar/render?cid=…`; u `src=` ga Google odbija s 400.
    Zato: urllib.parse.quote sa safe="" (bez toga `#` u ID-u praznika reže URL)."""
    def q(x):
        return urllib.parse.quote(x, safe="")
    return ("https://calendar.google.com/calendar/embed?height=650&wkst=2"
            f"&ctz=Europe%2FZagreb&mode={nacin}"
            f"&src={q(kalendar_id)}&color=%23009688"
            f"&src={q(KALENDAR_PRAZNICI_ID)}")


def _kartica_kalendar():
    """17.10.2026.: prikaz Google kalendara centra u portalu — SAMO ZA GLEDANJE.
    Uređivanje ide u samom Google kalendaru. Raspored i zauzetost učionica se NE vode odavde
    nego iz CRM-a — kalendar je pregled, a mjerodavna je kartica 🏫 Zauzetost učionica.

    VAŽNO o pristupu: ugradnja (iframe) prikazuje kalendar samo ako je kalendar javno dijeljen
    ILI ako je profesor u tom istom pregledniku prijavljen na Google račun koji ima pristup
    kalendaru. Administracijski kalendar nije javan, pa profesor koji nije prijavljen vidi
    Googleovu poruku o pristupu — zato je ispod i gumb za otvaranje u Google kalendaru."""
    st.caption("Kalendar **Administracija CAKI centar** — raspored slobodnih učionica i "
               "organizacija nastave. Ovdje je **samo za gledanje**; za uređivanje otvorite "
               "kalendar u Googleu. Mjerodavna zauzetost grupa je u kartici 🏫 Zauzetost učionica.")
    # Samo jedan kalendar (odluka 17.10.2026.: "Administracija CAKI centar" je uvijek najaktualniji),
    # pa se birač ne prikazuje. Doda li se drugi red u KALENDARI_PORTALA, birač se pojavi sam.
    if len(KALENDARI_PORTALA) > 1:
        kalendar_id = dict(KALENDARI_PORTALA)[st.selectbox(
            "Kalendar", [n for n, _i in KALENDARI_PORTALA], key="kal_koji")]
    else:
        kalendar_id = KALENDARI_PORTALA[0][1]
    nacin = st.radio("Prikaz", ["WEEK", "AGENDA", "MONTH"], horizontal=True, key="kal_nacin",
                     format_func={"WEEK": "Tjedan", "AGENDA": "Popis", "MONTH": "Mjesec"}.get)
    # st.components.v1.iframe je najavljen za uklanjanje poslije 1.6.2026.; st.iframe je novi
    # naziv. Podržavamo oba da kartica ne pukne ni na staroj ni na novoj verziji Streamlita.
    url_kal = _kalendar_url(kalendar_id, nacin)
    try:
        st.iframe(url_kal, height=650)
    except AttributeError:
        _components.iframe(url_kal, height=650, scrolling=True)
    st.caption("Ako kalendar piše da nemate pristup: prijavite se u ovom pregledniku na Google "
               "račun kojem je kalendar podijeljen, pa osvježite stranicu.")
    st.link_button("↗ Otvori u Google kalendaru", "https://calendar.google.com/calendar/r")


# ------------------------------------------------------------------ ✅ Zadaci od admina (2.11.2026.)

_BOJE_HITNOSTI = {"Hitno": ("#fde2e1", "#9b1c14"), "Važno": ("#fff0e0", "#8a4207"),
                  "Normalno": ("#e4f3ea", "#1b6b3d"), "Kad stignemo": ("#e6effb", "#174f92")}


def _moji_zadaci(nastavnik) -> pd.DataFrame:
    """Samo zadaci u kojima je ovaj profesor naveden (admin ga odabere u „Za koga”)."""
    import pipeline_upisi as _pz
    df = _ucitaj(_pz.ZADACI_TAB)
    if df is None or df.empty or "za" not in df.columns:
        return pd.DataFrame(columns=_pz.ZADACI_HEADERS)
    for h in _pz.ZADACI_HEADERS:
        if h not in df.columns:
            df[h] = ""
        df[h] = df[h].astype(str).replace({"nan": "", "None": ""})
    df = df[df["skriveno"].str.strip().str.lower() != "da"]
    return _pz.poredaj_zadatke(_pz.zadaci_za(df, osoba=nastavnik))


def _broj_mojih_zadataka(nastavnik) -> int:
    try:
        d = _moji_zadaci(nastavnik)
        return int((d["status"] != "Gotovo").sum())
    except Exception:
        return 0


def _oznaci_moj_zadatak(sheet, zid, kljuc, nastavnik):
    import pipeline_upisi as _pz
    try:
        _pz.oznaci_zadatak(sheet, zid, bool(st.session_state.get(kljuc)), nastavnik)
    except ValueError as e:
        _poruka("error", str(e))
    st.cache_data.clear()


def _kartica_zadaci(sheet, nastavnik):
    import html as _html_mod
    import pipeline_upisi as _pz
    st.caption("Zadaci koje su ti zadali Caki ili Neira. Kad ga odradiš, označi kvačicom — oni to odmah vide.")
    d = _moji_zadaci(nastavnik)
    otv, got = d[d["status"] != "Gotovo"], d[d["status"] == "Gotovo"]
    if otv.empty:
        st.info("Nemaš otvorenih zadataka. 🎉")

    def redak(r, gotov):
        c1, c2 = st.columns([0.06, 0.94], vertical_alignment="top")
        k = f"pz_cb_{r['zadatak_id']}"
        st.session_state[k] = gotov
        c1.checkbox("Gotovo", key=k, label_visibility="collapsed", on_change=_oznaci_moj_zadatak,
                    args=(sheet, r["zadatak_id"], k, nastavnik))
        poz, boja = _BOJE_HITNOSTI.get(r.get("hitnost", ""), ("#eceff3", "#2b3445"))
        meta = [f'<span style="background:{poz};color:{boja};font-weight:600;font-size:12px;padding:2px 8px;'
                f'border-radius:999px">{_html_mod.escape(r.get("hitnost", ""))}</span>']
        if r.get("kreirao"):
            meta.append(f'od {_html_mod.escape(r["kreirao"])}')
        if r.get("rok"):
            meta.append(("⚠️ kasni · " if _pz.zadatak_kasni(r) else "") + f'rok {str(r["rok"])[8:10]}.{str(r["rok"])[5:7]}.')
        if r.get("ime_djeteta"):
            meta.append(f'👤 {_html_mod.escape(r["ime_djeteta"])}')
        stil_t = "opacity:.6;text-decoration:line-through" if gotov else ""
        c2.markdown(f'<div style="font-size:15px;{stil_t}">{_html_mod.escape(r.get("tekst", ""))}</div>'
                    f'<div style="font-size:12px;color:#5a6375;margin-top:3px">{" · ".join(meta)}</div>',
                    unsafe_allow_html=True)

    for _, r in otv.iterrows():
        redak(r.to_dict(), False)
    if not got.empty:
        with st.expander(f"✓ Gotovo ({len(got)})"):
            for _, r in got.head(30).iterrows():
                redak(r.to_dict(), True)


def tip_profesora(radi: dict, n_ucenika: int, n_blokova: int) -> str:
    """4.11.2026. (Caki): dvije vrste profesora — pretežno INSTRUKCIJE ili pretežno GRUPE (Matura/Upisi).
    Po tome se slaže redoslijed kartica i što je prvo na 🏠 Danas. Čista funkcija.
    · predaje samo instrukcije → „instrukcije”; nema instrukcija → „grupe”;
    · oboje (ili prazan Nastavnici.programi) → što ima više: aktivnih učenika na instrukcijama ili
      grupnih termina u tjednu (jedan učenik ≈ jedan sat tjedno, jedna grupa = jedan sat tjedno)."""
    ins = bool(radi.get("Instrukcije"))
    grupe = bool(radi.get("Matura")) or bool(radi.get("Upisi"))
    if ins and not grupe:
        return "instrukcije"
    if grupe and not ins:
        return "grupe"
    return "grupe" if n_blokova > n_ucenika else "instrukcije"


def _broj_mojih_blokova(nastavnik) -> int:
    """Koliko grupnih termina (Matura + Upisi) profesor ima u tjednu. Greška → 0 (ne ruši portal)."""
    try:
        razdoblja, praznici = _razdoblja_i_praznici()
        return len(_danas.moji_blokovi(_ucitaj("Grupe"), _ucitaj(naziv_taba_rasporeda_mature(SEZONA)),
                                       razdoblja, praznici, nastavnik, _ucitaj(BLOKOVI_TAB)))
    except Exception:                                   # noqa: BLE001
        return 0


def _siri_stranicu():
    """3.11.2026.: širinu i izgled sada daje caki_tema (kao CRM admin) — ovo ostaje radi kompatibilnosti."""
    return None


def _zaglavlje_portala(nastavnik, chipovi: str = ""):
    """Pozdrav + brzi brojevi + Osvježi/Odjava (kao zaglavlje kartice učenika u CRM-u)."""
    with tema.kutija("pp_zaglavlje"):
        a, b = st.columns([4, 1.4], vertical_alignment="center")
        with a:
            danas = sada_zagreb().date()
            tema.html_(f'<div class="kc-pozdrav">CAKI portal za profesore · {_dan_datum(str(danas))}{danas.year}.</div>'
                       f'<div class="kc-h1">🎓 {html_escape(nastavnik)}</div>'
                       + (f'<div class="kc-chips" style="margin-top:6px">{chipovi}</div>' if chipovi else ""))
        with b:
            with st.container(horizontal=True, horizontal_alignment="right"):
                # 21.10.2026. (Cakijev zahtjev): podaci se čitaju iz Sheeta kroz cache — ovaj gumb ga isprazni.
                if st.button("🔄 Osvježi", help="Ponovno pročitaj podatke iz Sheeta (npr. admin ti je upravo "
                                                "dodijelio učenika ili promijenio raspored)."):
                    st.cache_data.clear()
                    st.rerun()
                if st.button("🚪 Odjava"):
                    st.session_state.pop("instruktor_prijavljen", None)
                    st.session_state.pop("pp_aktivna", None)
                    st.session_state.pop("instr_ucenik", None)
                    st.rerun()


def prikazi_portal_profesora():
    tema.primijeni()   # 3.11.2026.: tema kao CRM admin — mora biti prije ijednog elementa
    sheet = _init_sheet()
    nastavnik = _prijava()
    # 18.10.2026.: suradnik na modelu najma (npr. Slađana) vidi SAMO svoje termine i zauzetost —
    # nema pristup učenicima, dodjelama, instrukcijama ni financijama (Cakijeva odluka).
    # Najmoprimac nema učenike ni grupe → zaglavlje bez brojeva.
    if je_najmoprimac(_ucitaj(PROFILI_PROFESORA_TAB), nastavnik):
        _zaglavlje_portala(nastavnik)
        if "_prof_poruka" in st.session_state:
            vrsta, tekst = st.session_state.pop("_prof_poruka")
            getattr(st, vrsta)(tekst)
        k = tema.nav(["🔑 Moji termini", "🏫 Zauzetost učionica", "📅 Kalendar centra"], "pp")
        {"🔑 Moji termini": lambda: _kartica_najam(sheet, nastavnik), "🏫 Zauzetost učionica": _kartica_zauzetost,
         "📅 Kalendar centra": _kartica_kalendar}[k]()
        return

    df_n_prog = _ucitaj("Nastavnici")
    smije_gotovinu = smije_naplatu_gotovinom(df_n_prog, nastavnik)
    n_upita = _broj_neodgovorenih_upita(nastavnik)
    # 21.10.2026. (Cakijev zahtjev): profesor može predavati više programa (Matura + Instrukcije + Upisi).
    # Vidi samo kartice svojih programa; prazan stupac Nastavnici.programi = vidi sve, kao dosad.
    radi = {p_: nastavnik_radi_program(df_n_prog, nastavnik, p_) for p_ in PROGRAMI_NASTAVNIKA}
    n_zad = _broj_mojih_zadataka(nastavnik)   # 2.11.2026.: zadaci od admina
    # 4.11.2026. (Caki): instrukcije ili grupe — što je profesoru glavno ide prvo (kartice, Danas, zaglavlje)
    n_ucenika = len(_moji_ucenici(nastavnik)) if radi["Instrukcije"] else 0
    n_blokova = _broj_mojih_blokova(nastavnik) if (radi["Matura"] or radi["Upisi"]) else 0
    tip = tip_profesora(radi, n_ucenika, n_blokova)
    chipovi = []
    if radi["Instrukcije"]:
        chipovi.append(tema.chip(f"📝 Instrukcije: {n_ucenika} učenika", "b" if tip == "instrukcije" else ""))
    if radi["Matura"] or radi["Upisi"]:
        chipovi.append(tema.chip(f"👥 Grupe: {n_blokova} termina tjedno", "b" if tip == "grupe" else ""))
    _zaglavlje_portala(nastavnik, " ".join(chipovi))
    if "_prof_poruka" in st.session_state:
        vrsta, tekst = st.session_state.pop("_prof_poruka")
        getattr(st, vrsta)(tekst)
    # 3.11.2026. (Claude, redizajn): traka kartica od gumba — iscrtava se SAMO odabrana kartica
    # (prije st.tabs: svih 12 kartica se računalo na svaki klik → sporo i puno čitanja Sheeta).
    # Redoslijed po učestalosti: Danas → Učenici (upis termina) → Moji termini → grupe → ostalo.
    redom = [("🏠 Danas", lambda: _kartica_danas(nastavnik, tip))]
    k_instr, k_grupe = [], []
    if radi["Instrukcije"]:
        k_instr = [("👩‍🎓 Učenici", lambda: _kartica_ucenici(sheet, nastavnik, smije_gotovinu)),
                   ("📋 Moji termini", lambda: _kartica_instrukcije(sheet, nastavnik, smije_gotovinu))]
    if radi["Matura"]:
        k_grupe += [("🎓 Matura", lambda: _kartica_matura(sheet, nastavnik))]
    if radi["Upisi"]:
        k_grupe += [("👥 Grupe", lambda: _kartica_dolasci(sheet, nastavnik)),
                    ("🧩 Blokovi", lambda: _kartica_blokovi(sheet, nastavnik))]
    redom += (k_grupe + k_instr) if tip == "grupe" else (k_instr + k_grupe)
    redom += [(f"✅ Zadaci ({n_zad})" if n_zad else "✅ Zadaci", lambda: _kartica_zadaci(sheet, nastavnik))]
    if radi["Instrukcije"]:
        redom += [(f"📥 Novi upiti ({n_upita})" if n_upita else "📥 Novi upiti", lambda: _kartica_upiti(sheet, nastavnik)),
                  ("🗓️ Dostupnost", lambda: _kartica_dostupnost(sheet, nastavnik))]
    redom += [("📄 Izvještaj", lambda: _kartica_izvjestaj(sheet, nastavnik)),
              ("🏫 Učionice", _kartica_zauzetost),
              ("📅 Kalendar", _kartica_kalendar)]
    aktivna = tema.nav([n_ for n_, _f in redom], "pp")
    import re as _re
    dict((_re.sub(r"\s*\(\d+\)$", "", n_), f_) for n_, f_ in redom)[aktivna]()
