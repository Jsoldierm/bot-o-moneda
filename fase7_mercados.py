"""
FASE 7 · Precios del IBEX 35, de Europa y del S&P 500 para el juego de la pestaña Aprende.

Descarga con yfinance (igual que la Fase 1) los precios ajustados desde finales de 2022 y los guarda en
data/mercados/. El juego carga todas las empresas que encuentre ahí: así puedes invertir en cualquiera,
no solo en las 5 del proyecto.

- IBEX 35: lista de abajo (la composición cambia con el tiempo; puedes editarla).
- Europa: lista de abajo con unas 490 grandes empresas europeas de 15 países (las mayores de cada bolsa,
  parecida al STOXX Europe 600). Las que no cotizan en euros (Reino Unido, Suiza, Suecia, Dinamarca,
  Noruega y Polonia) se pasan a euros con el cambio de cada día. Se guardan ya en euros.
- S&P 500: la lista se descarga al ejecutar (tabla pública del repositorio datasets/s-and-p-500-companies).
- Cambio EUR/USD (EURUSD=X): para pasar a euros las acciones de EE. UU.
- Otros activos: bitcoin (ya en euros), oro, plata y cobre (futuros en dólares, pasados a euros) y el dólar
  (lo que vale 1 $ en euros cada día). No hay precio diario público del diamante, así que no se incluye.

Uso (una sola vez, con internet; tarda unos minutos):  python fase7_mercados.py
"""

from pathlib import Path

import pandas as pd
import yfinance as yf

INICIO = "2022-09-01"   # unos meses antes: las variables necesitan 20 días previos
DESTINO = Path("data/mercados")
LISTA_SP500 = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"

IBEX35 = {
    "ACS.MC": "ACS", "ACX.MC": "Acerinox", "AENA.MC": "Aena", "AMS.MC": "Amadeus", "ANA.MC": "Acciona",
    "ANE.MC": "Acciona Energía", "BBVA.MC": "BBVA", "BKT.MC": "Bankinter", "CABK.MC": "CaixaBank",
    "CLNX.MC": "Cellnex", "COL.MC": "Colonial", "ELE.MC": "Endesa", "ENG.MC": "Enagás", "FDR.MC": "Fluidra",
    "FER.MC": "Ferrovial", "GRF.MC": "Grifols", "IAG.MC": "IAG", "IDR.MC": "Indra", "LOG.MC": "Logista",
    "MAP.MC": "Mapfre", "MRL.MC": "Merlin Properties", "MTS.MC": "ArcelorMittal", "NTGY.MC": "Naturgy",
    "PUIG.MC": "Puig", "RED.MC": "Redeia", "ROVI.MC": "Rovi", "SAB.MC": "Banco Sabadell", "SCYR.MC": "Sacyr",
    "SLR.MC": "Solaria", "UNI.MC": "Unicaja",
    # Inditex, Santander, Iberdrola, Telefónica y Repsol ya están en data/ (Fase 1)
}

# Grandes empresas europeas (sin las españolas, que ya están arriba). Formato: "TICKER:Nombre", separadas por «;».
# La composición cambia con el tiempo; puedes editarla. Las que Yahoo no tenga se descartan solas.
_EUROPA = {
    "Alemania": "ADS.DE:adidas;ALV.DE:Allianz;BAS.DE:BASF;BAYN.DE:Bayer;BEI.DE:Beiersdorf;BMW.DE:BMW;BNR.DE:Brenntag;"
        "CBK.DE:Commerzbank;CON.DE:Continental;1COV.DE:Covestro;DTG.DE:Daimler Truck;DBK.DE:Deutsche Bank;"
        "DB1.DE:Deutsche Börse;DHL.DE:DHL Group;DTE.DE:Deutsche Telekom;EOAN.DE:E.ON;FRE.DE:Fresenius;"
        "FME.DE:Fresenius Medical Care;HNR1.DE:Hannover Rück;HEI.DE:Heidelberg Materials;HEN3.DE:Henkel;"
        "IFX.DE:Infineon;MBG.DE:Mercedes-Benz;MRK.DE:Merck KGaA;MTX.DE:MTU Aero Engines;MUV2.DE:Munich Re;"
        "P911.DE:Porsche;PAH3.DE:Porsche SE;QIA.DE:Qiagen;RHM.DE:Rheinmetall;RWE.DE:RWE;SAP.DE:SAP;"
        "SRT3.DE:Sartorius;SIE.DE:Siemens;ENR.DE:Siemens Energy;SHL.DE:Siemens Healthineers;SY1.DE:Symrise;"
        "VOW3.DE:Volkswagen;VNA.DE:Vonovia;ZAL.DE:Zalando;LEG.DE:LEG Immobilien;TLX.DE:Talanx;NEM.DE:Nemetschek;"
        "G1A.DE:GEA;KGX.DE:Kion;LHA.DE:Lufthansa;PUM.DE:Puma;EVK.DE:Evonik;HLAG.DE:Hapag-Lloyd;AIXA.DE:Aixtron;"
        "BOSS.DE:Hugo Boss;FRA.DE:Fraport;HOT.DE:Hochtief;8TRA.DE:Traton;HAG.DE:Hensoldt;RAA.DE:Rational;"
        "AFX.DE:Carl Zeiss Meditec;WCH.DE:Wacker Chemie;BC8.DE:Bechtle;LXS.DE:Lanxess;DHER.DE:Delivery Hero;"
        "TKA.DE:thyssenkrupp;EVD.DE:CTS Eventim;KBX.DE:Knorr-Bremse;SDF.DE:K+S;G24.DE:Scout24;TMV.DE:TeamViewer;"
        "HFG.DE:HelloFresh;NDX1.DE:Nordex;FNTN.DE:freenet;JUN3.DE:Jungheinrich;KRN.DE:Krones",
    "Francia": "AC.PA:Accor;AI.PA:Air Liquide;AIR.PA:Airbus;ALO.PA:Alstom;CS.PA:AXA;BNP.PA:BNP Paribas;"
        "EN.PA:Bouygues;BVI.PA:Bureau Veritas;CAP.PA:Capgemini;CA.PA:Carrefour;ACA.PA:Crédit Agricole;BN.PA:Danone;"
        "AM.PA:Dassault Aviation;DSY.PA:Dassault Systèmes;EDEN.PA:Edenred;ENGI.PA:Engie;EL.PA:EssilorLuxottica;"
        "ERF.PA:Eurofins;RMS.PA:Hermès;KER.PA:Kering;OR.PA:L'Oréal;LR.PA:Legrand;MC.PA:LVMH;ML.PA:Michelin;"
        "ORA.PA:Orange;RI.PA:Pernod Ricard;PUB.PA:Publicis;RNO.PA:Renault;SAF.PA:Safran;SGO.PA:Saint-Gobain;"
        "SAN.PA:Sanofi;SU.PA:Schneider Electric;GLE.PA:Société Générale;STMPA.PA:STMicroelectronics;"
        "TEP.PA:Teleperformance;HO.PA:Thales;TTE.PA:TotalEnergies;URW.PA:Unibail-Rodamco-Westfield;VIE.PA:Veolia;"
        "DG.PA:Vinci;VIV.PA:Vivendi;AMUN.PA:Amundi;BIM.PA:bioMérieux;COV.PA:Covivio;GFC.PA:Gecina;GET.PA:Getlink;"
        "IPN.PA:Ipsen;SW.PA:Sodexo;FR.PA:Valeo;RXL.PA:Rexel;SPIE.PA:SPIE;ELIS.PA:Elis;SOI.PA:Soitec;SCR.PA:SCOR;"
        "RCO.PA:Rémy Cointreau;FGR.PA:Eiffage;NK.PA:Imerys;UBI.PA:Ubisoft;ADP.PA:Aéroports de Paris;ERA.PA:Eramet;"
        "AF.PA:Air France-KLM;TFI.PA:TF1;SK.PA:SEB;VK.PA:Vallourec;NEX.PA:Nexans;DIM.PA:Sartorius Stedim;"
        "RF.PA:Eurazeo;WLN.PA:Worldline;AKE.PA:Arkema;LI.PA:Klépierre;BOL.PA:Bolloré;FDJ.PA:FDJ;SOP.PA:Sopra Steria",
    "Países Bajos": "ADYEN.AS:Adyen;AD.AS:Ahold Delhaize;AKZA.AS:Akzo Nobel;ASM.AS:ASM International;ASML.AS:ASML;"
        "ASRNL.AS:ASR Nederland;BESI.AS:BE Semiconductor;DSFIR.AS:DSM-Firmenich;EXO.AS:Exor;HEIA.AS:Heineken;"
        "IMCD.AS:IMCD;INGA.AS:ING;KPN.AS:KPN;NN.AS:NN Group;PHIA.AS:Philips;PRX.AS:Prosus;RAND.AS:Randstad;"
        "WKL.AS:Wolters Kluwer;AGN.AS:Aegon;ABN.AS:ABN AMRO;JDEP.AS:JDE Peet's;SBMO.AS:SBM Offshore;AALB.AS:Aalberts;"
        "VPK.AS:Vopak;UMG.AS:Universal Music;FUR.AS:Fugro;ARCAD.AS:Arcadis;HEIO.AS:Heineken Holding",
    "Bélgica": "ABI.BR:AB InBev;ARGX.BR:argenx;UCB.BR:UCB;KBC.BR:KBC;SOLB.BR:Solvay;SYENS.BR:Syensqo;AGS.BR:Ageas;"
        "ACKB.BR:Ackermans & van Haaren;GBLB.BR:GBL;SOF.BR:Sofina;ELI.BR:Elia;UMI.BR:Umicore;DIE.BR:D'Ieteren;"
        "LOTB.BR:Lotus Bakeries;WDP.BR:WDP;COFB.BR:Cofinimmo;AED.BR:Aedifica;PROX.BR:Proximus",
    "Italia": "ENEL.MI:Enel;ENI.MI:Eni;RACE.MI:Ferrari;ISP.MI:Intesa Sanpaolo;UCG.MI:UniCredit;STLAM.MI:Stellantis;"
        "G.MI:Generali;PST.MI:Poste Italiane;TRN.MI:Terna;SRG.MI:Snam;MB.MI:Mediobanca;BAMI.MI:Banco BPM;"
        "BPE.MI:BPER Banca;FBK.MI:FinecoBank;PRY.MI:Prysmian;MONC.MI:Moncler;LDO.MI:Leonardo;CPR.MI:Campari;"
        "TIT.MI:Telecom Italia;A2A.MI:A2A;HER.MI:Hera;IG.MI:Italgas;REC.MI:Recordati;DIA.MI:DiaSorin;"
        "AMP.MI:Amplifon;NEXI.MI:Nexi;IVG.MI:Iveco;PIRC.MI:Pirelli;INW.MI:Inwit;BMED.MI:Banca Mediolanum;"
        "UNI.MI:Unipol;AZM.MI:Azimut;BC.MI:Brunello Cucinelli;SPM.MI:Saipem;TEN.MI:Tenaris;BMPS.MI:Monte dei Paschi;"
        "ERG.MI:ERG;IP.MI:Interpump;BZU.MI:Buzzi",
    "Finlandia": "NOKIA.HE:Nokia;NDA-FI.HE:Nordea;SAMPO.HE:Sampo;KNEBV.HE:Kone;NESTE.HE:Neste;UPM.HE:UPM;"
        "STERV.HE:Stora Enso;FORTUM.HE:Fortum;WRT1V.HE:Wärtsilä;ELISA.HE:Elisa;METSO.HE:Metso;KESKOB.HE:Kesko;"
        "OUT1V.HE:Outokumpu;HUH1V.HE:Huhtamäki;ORNBV.HE:Orion;VALMT.HE:Valmet;KCR.HE:Konecranes;"
        "TIETO.HE:Tietoevry;CGCBV.HE:Cargotec",
    "Irlanda": "BIRG.IR:Bank of Ireland;A5G.IR:AIB;KRZ.IR:Kerry Group;KRX.IR:Kingspan;GL9.IR:Glanbia;RYA.IR:Ryanair",
    "Portugal": "EDP.LS:EDP;EDPR.LS:EDP Renováveis;GALP.LS:Galp;JMT.LS:Jerónimo Martins;BCP.LS:BCP;NOS.LS:NOS;"
        "SON.LS:Sonae;NVG.LS:Navigator;RENE.LS:REN",
    "Austria": "EBS.VI:Erste Group;OMV.VI:OMV;VER.VI:Verbund;VOE.VI:voestalpine;RBI.VI:Raiffeisen;ANDR.VI:Andritz;"
        "WIE.VI:Wienerberger;BG.VI:BAWAG;POST.VI:Österreichische Post",
    "Reino Unido": "SHEL.L:Shell;AZN.L:AstraZeneca;HSBA.L:HSBC;ULVR.L:Unilever;BP.L:BP;GSK.L:GSK;RIO.L:Rio Tinto;"
        "REL.L:RELX;DGE.L:Diageo;BATS.L:British American Tobacco;LSEG.L:London Stock Exchange;GLEN.L:Glencore;"
        "BARC.L:Barclays;LLOY.L:Lloyds;NWG.L:NatWest;RR.L:Rolls-Royce;BA.L:BAE Systems;NG.L:National Grid;"
        "CPG.L:Compass;AAL.L:Anglo American;PRU.L:Prudential;VOD.L:Vodafone;TSCO.L:Tesco;HLN.L:Haleon;"
        "EXPN.L:Experian;AV.L:Aviva;LGEN.L:Legal & General;IMB.L:Imperial Brands;RKT.L:Reckitt;SSE.L:SSE;"
        "STAN.L:Standard Chartered;ABF.L:Associated British Foods;ANTO.L:Antofagasta;AHT.L:Ashtead;BT-A.L:BT;"
        "BNZL.L:Bunzl;CNA.L:Centrica;CRDA.L:Croda;DCC.L:DCC;ENT.L:Entain;FRES.L:Fresnillo;HLMA.L:Halma;"
        "IHG.L:InterContinental Hotels;III.L:3i;INF.L:Informa;ITRK.L:Intertek;JD.L:JD Sports;KGF.L:Kingfisher;"
        "LAND.L:Land Securities;MKS.L:Marks & Spencer;MNDI.L:Mondi;NXT.L:Next;PSON.L:Pearson;PSN.L:Persimmon;"
        "BDEV.L:Barratt;RTO.L:Rentokil;SGE.L:Sage;SBRY.L:Sainsbury's;SDR.L:Schroders;SGRO.L:Segro;SMIN.L:Smiths;"
        "SN.L:Smith & Nephew;SPX.L:Spirax;SVT.L:Severn Trent;UU.L:United Utilities;WPP.L:WPP;WTB.L:Whitbread;"
        "AUTO.L:Auto Trader;BKG.L:Berkeley;BRBY.L:Burberry;EZJ.L:easyJet;HIK.L:Hikma;HWDN.L:Howden;ICG.L:ICG;"
        "PHNX.L:Phoenix;RMV.L:Rightmove;TW.L:Taylor Wimpey;WEIR.L:Weir;MNG.L:M&G;ADM.L:Admiral;BEZ.L:Beazley;"
        "CCH.L:Coca-Cola HBC;DPLM.L:Diploma;AAF.L:Airtel Africa;IMI.L:IMI;STJ.L:St James's Place;UTG.L:Unite;"
        "BME.L:B&M;LMP.L:LondonMetric;HSX.L:Hiscox;SMDS.L:DS Smith;WISE.L:Wise",
    "Suiza": "NESN.SW:Nestlé;NOVN.SW:Novartis;ROG.SW:Roche;UBSG.SW:UBS;ZURN.SW:Zurich Insurance;ABBN.SW:ABB;"
        "CFR.SW:Richemont;LONN.SW:Lonza;SIKA.SW:Sika;GIVN.SW:Givaudan;ALC.SW:Alcon;HOLN.SW:Holcim;SREN.SW:Swiss Re;"
        "PGHN.SW:Partners Group;SCMN.SW:Swisscom;GEBN.SW:Geberit;SLHN.SW:Swiss Life;SOON.SW:Sonova;LOGN.SW:Logitech;"
        "KNIN.SW:Kuehne+Nagel;STMN.SW:Straumann;SGSN.SW:SGS;SCHP.SW:Schindler;UHR.SW:Swatch;BAER.SW:Julius Bär;"
        "VACN.SW:VAT Group;LISN.SW:Lindt;EMSN.SW:EMS-Chemie;TEMN.SW:Temenos;BARN.SW:Barry Callebaut;"
        "SPSN.SW:Swiss Prime Site;HELN.SW:Helvetia;ADEN.SW:Adecco;CLN.SW:Clariant;BEAN.SW:Belimo;SQN.SW:Swissquote;"
        "PSPN.SW:PSP Swiss Property;FHZN.SW:Flughafen Zürich;SUN.SW:Sulzer;BALN.SW:Bâloise;BUCN.SW:Bucher;"
        "GF.SW:Georg Fischer",
    "Suecia": "ATCO-A.ST:Atlas Copco;INVE-B.ST:Investor;VOLV-B.ST:Volvo;ERIC-B.ST:Ericsson;HM-B.ST:H&M;SEB-A.ST:SEB;"
        "SHB-A.ST:Handelsbanken;SWED-A.ST:Swedbank;ASSA-B.ST:Assa Abloy;SAND.ST:Sandvik;HEXA-B.ST:Hexagon;"
        "ESSITY-B.ST:Essity;EVO.ST:Evolution;SKF-B.ST:SKF;ALFA.ST:Alfa Laval;EPI-A.ST:Epiroc;TELIA.ST:Telia;"
        "BOL.ST:Boliden;SCA-B.ST:SCA;SAAB-B.ST:Saab;NIBE-B.ST:NIBE;INDU-C.ST:Industrivärden;LIFCO-B.ST:Lifco;"
        "ADDT-B.ST:Addtech;GETI-B.ST:Getinge;KINV-B.ST:Kinnevik;TEL2-B.ST:Tele2;SKA-B.ST:Skanska;"
        "TREL-B.ST:Trelleborg;HUSQ-B.ST:Husqvarna;CAST.ST:Castellum;ELUX-B.ST:Electrolux;INDT.ST:Indutrade;"
        "BEIJ-B.ST:Beijer Ref;SECU-B.ST:Securitas;AXFO.ST:Axfood;HOLM-B.ST:Holmen;LATO-B.ST:Latour;"
        "SAGA-B.ST:Sagax;EQT.ST:EQT;SSAB-A.ST:SSAB;AAK.ST:AAK",
    "Dinamarca": "NOVO-B.CO:Novo Nordisk;DSV.CO:DSV;ORSTED.CO:Ørsted;MAERSK-B.CO:Maersk;CARL-B.CO:Carlsberg;"
        "COLO-B.CO:Coloplast;DANSKE.CO:Danske Bank;GMAB.CO:Genmab;VWS.CO:Vestas;PNDORA.CO:Pandora;"
        "NSIS-B.CO:Novonesis;TRYG.CO:Tryg;DEMANT.CO:Demant;GN.CO:GN Store Nord;ROCK-B.CO:Rockwool;AMBU-B.CO:Ambu;"
        "JYSK.CO:Jyske Bank;ISS.CO:ISS;NKT.CO:NKT;ZEAL.CO:Zealand Pharma;BAVA.CO:Bavarian Nordic;"
        "FLS.CO:FLSmidth;RBREW.CO:Royal Unibrew",
    "Noruega": "EQNR.OL:Equinor;DNB.OL:DNB;TEL.OL:Telenor;MOWI.OL:Mowi;NHY.OL:Norsk Hydro;ORK.OL:Orkla;YAR.OL:Yara;"
        "AKRBP.OL:Aker BP;KOG.OL:Kongsberg;GJF.OL:Gjensidige;SALM.OL:SalMar;STB.OL:Storebrand;SUBC.OL:Subsea 7;"
        "TOM.OL:Tomra;AKER.OL:Aker;FRO.OL:Frontline;NOD.OL:Nordic Semiconductor;SCHA.OL:Schibsted;BAKKA.OL:Bakkafrost",
    "Polonia": "PKO.WA:PKO BP;PZU.WA:PZU;PEO.WA:Pekao;PKN.WA:Orlen;KGH.WA:KGHM;LPP.WA:LPP;DNP.WA:Dino;"
        "CDR.WA:CD Projekt;ALE.WA:Allegro;SPL.WA:Santander Bank Polska;MBK.WA:mBank",
}
EUROPA = {t: n for lista in _EUROPA.values() for t, n in (x.split(":", 1) for x in lista.split(";"))}

# Otros activos para el juego: ticker de Yahoo -> (nombre, grupo, ¿cotiza en dólares?)
OTROS = {"BTC-EUR": ("Bitcoin", "Cripto", False), "GC=F": ("Oro (gold)", "Materias primas", True),
         "SI=F": ("Plata (silver)", "Materias primas", True), "HG=F": ("Cobre (copper)", "Materias primas", True)}

# Divisa de cada bolsa (por la terminación del ticker). Las de Londres cotizan en peniques (1/100 de libra).
DIVISAS = {".L": ("EURGBP=X", 100), ".SW": ("EURCHF=X", 1), ".ST": ("EURSEK=X", 1), ".CO": ("EURDKK=X", 1),
           ".OL": ("EURNOK=X", 1), ".WA": ("EURPLN=X", 1)}


def cierres(tickers: list[str]) -> pd.DataFrame:
    """Precios de cierre ajustados de muchos tickers, en bloques de 100 (más rápido que uno a uno)."""
    partes = []
    for k in range(0, len(tickers), 100):
        bloque = tickers[k:k + 100]
        df = yf.download(bloque, start=INICIO, auto_adjust=True, progress=False, threads=True)
        c = df["Close"] if isinstance(df.columns, pd.MultiIndex) else df[["Close"]].rename(columns={"Close": bloque[0]})
        partes.append(c)
        print(f"  {min(k + 100, len(tickers))}/{len(tickers)}")
    return pd.concat(partes, axis=1).dropna(axis=1, how="all")


def cambio(par: str) -> pd.Series:
    fx = yf.download(par, start=INICIO, auto_adjust=True, progress=False)["Close"]
    return (fx.iloc[:, 0] if isinstance(fx, pd.DataFrame) else fx).rename("Close")


def a_euros(tabla: pd.DataFrame) -> pd.DataFrame:
    """Pasa a euros cada acción europea que no cotiza en euros, con el cambio de cada día.
    Descarta las que tienen un salto imposible (más del 60 % en un día), que suele ser un error de Yahoo."""
    tabla = tabla.copy()
    for fin, (par, divisor) in DIVISAS.items():
        cols = [t for t in tabla.columns if t.endswith(fin)]
        if not cols:
            continue
        fx = cambio(par)
        fx = fx.reindex(fx.index.union(tabla.index)).ffill().reindex(tabla.index)
        tabla[cols] = tabla[cols].div(divisor).div(fx, axis=0)
    saltos = tabla.pct_change(fill_method=None).abs().max() > 0.6
    if saltos.any():
        print("  Descartadas por datos raros:", ", ".join(saltos[saltos].index))
    return tabla.loc[:, ~saltos].round(4)


def main():
    DESTINO.mkdir(parents=True, exist_ok=True)
    sp = pd.read_csv(LISTA_SP500)
    sp500 = {s.replace(".", "-"): n for s, n in zip(sp["Symbol"], sp["Security"])}   # BRK.B -> BRK-B en Yahoo

    print("IBEX 35…")
    ibex = cierres(list(IBEX35))
    print(f"Europa ({len(EUROPA)} empresas)…")
    europa = a_euros(cierres(list(EUROPA)))
    print("S&P 500…")
    usa = cierres(list(sp500))
    print("Cambio EUR/USD…")
    fx = cambio("EURUSD=X")
    print("Bitcoin, oro, plata, cobre y dólar…")
    otros = cierres(list(OTROS))
    fx_o = fx.reindex(fx.index.union(otros.index)).ffill().reindex(otros.index)
    for t, (_, _, en_dolares) in OTROS.items():
        if en_dolares and t in otros.columns:
            otros[t] = otros[t] / fx_o                          # dólares -> euros con el cambio de ese día
    otros = otros.join((1 / fx).rename("USDEUR=X"), how="outer").round(4)   # 1 dólar en euros

    ibex.to_csv(DESTINO / "cierres_ibex35.csv")
    usa.to_csv(DESTINO / "cierres_sp500.csv")
    europa.to_csv(DESTINO / "cierres_europa.csv")
    fx.to_csv(DESTINO / "eurusd.csv")
    otros.to_csv(DESTINO / "cierres_otros.csv")
    nombres = ([(t, n, g) for t, (n, g, _) in OTROS.items() if t in otros.columns]
               + [("USDEUR=X", "Dólar (USD)", "Divisas")]
               + [(t, n, "IBEX 35") for t, n in IBEX35.items() if t in ibex.columns]
               + [(t, n, "Europa") for t, n in EUROPA.items() if t in europa.columns]
               + [(t, n, "S&P 500") for t, n in sp500.items() if t in usa.columns])
    pd.DataFrame(nombres, columns=["ticker", "nombre", "mercado"]).to_csv(DESTINO / "nombres.csv", index=False)
    print(f"\nGuardado en {DESTINO}/: {ibex.shape[1]} del IBEX 35, {europa.shape[1]} de Europa y {usa.shape[1]} del S&P 500.")


if __name__ == "__main__":
    main()
