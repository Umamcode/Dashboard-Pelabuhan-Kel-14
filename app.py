"""Dashboard Aktivitas Pelabuhan Indonesia 2021-2025 (Kelompok 14).

Versi web dari dashboard Power BI. Data dan rumus mengikuti model Power BI:
tabel Fakta_AktivitasPelabuhan, Dim_Pelabuhan, dan measure DAX yang sama.
"""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Dashboard Pelabuhan Indonesia 2021-2025", layout="wide")

DATA = Path(__file__).parent / "data"
WARNA_PEL = {"Belawan": "#118DFF", "Makassar": "#12239E", "Surabaya": "#E66C37", "Tanjung Priok": "#6B007B"}
JENIS = {"container": "Container", "dry_bulk": "Dry Bulk", "general_cargo": "General Cargo", "roro": "RoRo", "tanker": "Tanker"}
JENIS_ID = {"Container": "Kontainer", "Dry Bulk": "Curah Kering", "General Cargo": "Kargo Umum", "RoRo": "RoRo", "Tanker": "Tanker"}
WARNA_JENIS = {"Container": "#118DFF", "Dry Bulk": "#12239E", "General Cargo": "#E66C37", "RoRo": "#6B007B", "Tanker": "#E044A7"}
WILAYAH = {"Belawan": "Barat", "Tanjung Priok": "Tengah", "Surabaya": "Tengah", "Makassar": "Timur"}
LEBARAN = pd.to_datetime(["2021-05-13", "2022-05-02", "2023-04-22", "2024-04-10", "2025-03-31"])
PELABUHAN = list(WARNA_PEL)
TAHUN = [2021, 2022, 2023, 2024, 2025]


@st.cache_data
def muat():
    f = pd.read_csv(DATA / "aktivitas_pelabuhan.csv", parse_dates=["date"])
    f["tahun_bulan"] = f["date"].dt.strftime("%Y-%m")
    f["akhir_pekan"] = f["date"].dt.weekday >= 5
    jarak = f["date"].values[:, None] - LEBARAN.values[None, :]
    f["sekitar_lebaran"] = (abs(jarak) <= pd.Timedelta(days=7)).any(axis=1)
    # Fakta_JenisKapal: 5 jenis x 7.304 baris
    bagian = []
    for k, nama in JENIS.items():
        b = f[["date", "year", "month", "portname"]].copy()
        b["jenis"] = nama
        b["kunjungan"] = f[f"portcalls_{k}"]
        b["impor"] = f[f"import_{k}"]
        b["ekspor"] = f[f"export_{k}"]
        bagian.append(b)
    return f, pd.concat(bagian, ignore_index=True)


fakta, jenis_kapal = muat()


def singkat(v):
    v = float(v)
    for batas, akhiran in ((1e9, "bn"), (1e6, "M"), (1e3, "K")):
        if abs(v) >= batas:
            return f"{v / batas:.0f}{akhiran}"
    return f"{v:.0f}"


def kartu(judul, nilai):
    st.markdown(
        f"""<div style="border:1px solid #e5e5e5;border-radius:6px;padding:14px 16px;background:white">
        <div style="font-size:13px;color:#555">{judul}</div>
        <div style="font-size:30px;font-weight:600;color:#252423">{nilai}</div></div>""",
        unsafe_allow_html=True,
    )


def tata(fig, tinggi=360, legenda=True):
    fig.update_layout(
        height=tinggi, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="white", paper_bgcolor="white",
        showlegend=legenda, legend=dict(orientation="h", y=-0.15, x=0), font=dict(family="Segoe UI, Arial", size=12),
    )
    fig.update_xaxes(gridcolor="#eee")
    fig.update_yaxes(gridcolor="#eee")
    return fig


def judul_visual(teks, sub=None):
    st.markdown(f"**{teks}**" + (f"<br><span style='font-size:12px;color:#666'>{sub}</span>" if sub else ""), unsafe_allow_html=True)


def pilih_tahun(kunci):
    t = st.pills("Tahun", TAHUN, selection_mode="multi", key=kunci)
    return t or TAHUN


def pilih_pelabuhan(kunci):
    p = st.pills("Pelabuhan", PELABUHAN, selection_mode="multi", key=kunci)
    return p or PELABUHAN


# ---------------------------------------------------------------- Halaman 1
def ringkasan():
    st.subheader("Ringkasan")
    kiri, kanan = st.columns([3, 1.4])
    with kanan:
        bulan_list = sorted(fakta["tahun_bulan"].unique())
        nama = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()
        dari, sampai = st.select_slider("Tahun (rentang bulan)", bulan_list, value=(bulan_list[0], bulan_list[-1]),
                                        format_func=lambda b: f"{nama[int(b[5:]) - 1]} {b[:4]}")
        st.markdown("**Pelabuhan**")
        dipilih = [p for p in PELABUHAN if st.checkbox(p, key=f"r_{p}")] or PELABUHAN
    dalam = fakta["tahun_bulan"].between(dari, sampai) & fakta["portname"].isin(dipilih)
    f = fakta[dalam]
    jk = jenis_kapal[jenis_kapal["date"].dt.strftime("%Y-%m").between(dari, sampai) & jenis_kapal["portname"].isin(dipilih)]
    with kiri:
        k = st.columns(4)
        with k[0]: kartu("Total Kunjungan", singkat(f["portcalls"].sum()))
        with k[1]: kartu("Total Impor (ton)", singkat(f["import"].sum()))
        with k[2]: kartu("Total Ekspor (ton)", singkat(f["export"].sum()))
        with k[3]: kartu("Rata-rata Kapal per Hari", f"{f['portcalls'].mean():.2f}" if len(f) else "-")

    a, b = st.columns([3, 2])
    with a:
        judul_visual("Tren Kunjungan Kapal Bulanan per Pelabuhan", "Arahkan kursor ke garis untuk melihat angka tiap pelabuhan")
        bulan = f.groupby(["tahun_bulan", "portname"])["portcalls"].sum().reset_index()
        fig = go.Figure()
        for p in dipilih:
            d = bulan[bulan["portname"] == p]
            fig.add_scatter(x=d["tahun_bulan"], y=d["portcalls"], name=p, mode="lines", line=dict(color=WARNA_PEL[p], width=2.5, shape="spline"),
                            hovertemplate="%{y:,}")
        fig.update_layout(hovermode="x unified")
        fig.update_xaxes(type="category", tickangle=-90)
        st.plotly_chart(tata(fig, 520), width="stretch")
    with b:
        judul_visual("Impor vs Ekspor per Pelabuhan (ton)")
        g = f.groupby("portname")[["import", "export"]].sum().sort_values("import")
        fig = go.Figure()
        fig.add_bar(y=g.index, x=g["export"], name="Total Ekspor (ton)", orientation="h", marker_color="#12239E", hovertemplate="%{x:,.0f} ton")
        fig.add_bar(y=g.index, x=g["import"], name="Total Impor (ton)", orientation="h", marker_color="#118DFF", hovertemplate="%{x:,.0f} ton")
        fig.update_layout(barmode="group", legend_traceorder="reversed")
        st.plotly_chart(tata(fig, 230), width="stretch")
        judul_visual("Komposisi Kunjungan Kapal per Jenis")
        s = jk.groupby("jenis")["kunjungan"].sum().reindex(list(JENIS.values()))
        fig = go.Figure(go.Pie(labels=[JENIS_ID[j] for j in s.index], values=s.values, hole=0.6, sort=False,
                               marker_colors=[WARNA_JENIS[j] for j in s.index], texttemplate="%{value:.3s} (%{percent:.2%})", textposition="outside",
                               hovertemplate="%{label}: %{value:,} kunjungan (%{percent:.1%})<extra></extra>"))
        st.plotly_chart(tata(fig, 270), width="stretch")


# ---------------------------------------------------------------- Halaman 2
def perbandingan():
    st.subheader("Perbandingan Pelabuhan")
    tahun = pilih_tahun("p_tahun")
    f = fakta[fakta["year"].isin(tahun)]
    pilih = st.session_state.get("p_donat")  # pelabuhan yang diklik di donat
    fs = f[f["portname"] == pilih] if pilih else f

    a, b = st.columns([1.3, 1])
    with a:
        judul_visual("Kunjungan Kapal dan Pertumbuhan YoY per Pelabuhan", "YoY % = perubahan dibanding tahun sebelumnya")
        sumber = fakta[fakta["portname"] == pilih] if pilih else fakta
        per = sumber.pivot_table(index="portname", columns="year", values="portcalls", aggfunc="sum")
        per.loc["Total"] = per.sum()
        yoy = per.pct_change(axis=1) * 100
        tabel = pd.DataFrame(index=per.index)
        for t in tahun:
            tabel[(t, "Kunjungan")] = per[t].map("{:,.0f}".format)
            tabel[(t, "YoY %")] = yoy[t].map(lambda v: "" if pd.isna(v) else f"{v:.1f}%")
        tabel.columns = pd.MultiIndex.from_tuples(tabel.columns)
        tabel.index.name = "Pelabuhan"
        st.dataframe(tabel, width="stretch")
    with b:
        judul_visual("Kunjungan Kapal per Tahun dan Pelabuhan")
        g = fs.groupby(["year", "portname"])["portcalls"].sum().reset_index()
        fig = go.Figure()
        for p in PELABUHAN:
            d = g[g["portname"] == p]
            fig.add_bar(x=d["year"].astype(str), y=d["portcalls"], name=p, marker_color=WARNA_PEL[p], hovertemplate=p + ": %{y:,}<extra></extra>")
        fig.update_layout(barmode="group")
        st.plotly_chart(tata(fig, 300), width="stretch")

    c, d, e = st.columns([1.1, 1.1, 1.2])
    with c:
        judul_visual("Pangsa Kunjungan Kapal per Pelabuhan", "Klik nama pelabuhan di bawah donat untuk memfilter visual lain")
        s = f.groupby("portname")["portcalls"].sum().reindex(PELABUHAN)
        fig = go.Figure(go.Pie(labels=s.index, values=s.values, hole=0.6, sort=False, marker_colors=[WARNA_PEL[p] for p in s.index],
                               pull=[0.08 if p == pilih else 0 for p in s.index],
                               opacity=1, texttemplate="%{label}<br>%{percent:.2%}", textposition="outside",
                               hovertemplate="%{label}: %{value:,} kunjungan<extra></extra>"))
        if pilih:
            fig.update_traces(marker=dict(colors=[WARNA_PEL[p] if p == pilih else "#d9d9d9" for p in s.index]))
        fig.add_annotation(text=singkat(s.sum()), showarrow=False, font=dict(size=24))
        fig = tata(fig, 300, legenda=False)
        fig.update_layout(margin=dict(l=70, r=70, t=30, b=30))
        st.plotly_chart(fig, width="stretch")
        st.pills("Filter dari donat", PELABUHAN, key="p_donat", label_visibility="collapsed")
    with d:
        judul_visual("Selisih Estimasi Ekspor - Impor per Pelabuhan (ton)", "Negatif berarti impor lebih besar dari ekspor")
        g = fs.groupby("portname")[["export", "import"]].sum()
        g["selisih"] = g["export"] - g["import"]
        g = g.sort_values("selisih", ascending=False)
        fig = go.Figure(go.Bar(y=g.index, x=g["selisih"], orientation="h", marker_color="#118DFF",
                               text=[singkat(v) for v in g["selisih"]], textposition="auto", cliponaxis=False, hovertemplate="%{x:,.0f} ton<extra></extra>"))
        st.plotly_chart(tata(fig, 330, legenda=False), width="stretch")
    with e:
        judul_visual("Indikator Perbandingan Pelabuhan")
        total_semua = f["portcalls"].sum()
        g = fs.groupby("portname").agg(kunj=("portcalls", "sum"), hari=("portcalls", "mean"), imp=("import", "sum"), eks=("export", "sum"))
        rows = [{"Pelabuhan": p, "Wilayah": WILAYAH[p], "Kapal/Hari": f"{r.hari:.2f}", "Rasio Ekspor Impor": f"{r.eks / r.imp:.2f}",
                 "Kontribusi": f"{r.kunj / total_semua:.1%}"} for p, r in g.iterrows()]
        rows.append({"Pelabuhan": "Total", "Wilayah": "", "Kapal/Hari": f"{fs['portcalls'].mean():.2f}",
                     "Rasio Ekspor Impor": f"{fs['export'].sum() / fs['import'].sum():.2f}", "Kontribusi": f"{fs['portcalls'].sum() / total_semua:.1%}"})
        st.dataframe(pd.DataFrame(rows).set_index("Pelabuhan"), width="stretch")


# ---------------------------------------------------------------- Halaman 3
def pola_waktu():
    st.subheader("Pola Waktu dan Jenis Kapal")
    a, b = st.columns([1, 1.4])
    with a: tahun = pilih_tahun("w_tahun")
    with b: pel = pilih_pelabuhan("w_pel")
    f = fakta[fakta["year"].isin(tahun) & fakta["portname"].isin(pel)]
    jk = jenis_kapal[jenis_kapal["year"].isin(tahun) & jenis_kapal["portname"].isin(pel)]

    a, b = st.columns(2)
    with a:
        judul_visual("Pola Musiman: Kunjungan dan Indeks Musiman per Bulan", "Indeks 100 = rata-rata bulanan; di atas 100 berarti lebih ramai")
        m = f.groupby("month")["portcalls"].sum()
        indeks = m / m.mean() * 100
        fig = go.Figure()
        fig.add_bar(x=m.index, y=m.values, name="Total Kunjungan", marker_color="#118DFF", hovertemplate="Bulan %{x}: %{y:,} kunjungan<extra></extra>")
        fig.add_scatter(x=indeks.index, y=indeks.values, name="Indeks Musiman", yaxis="y2", mode="lines", line=dict(color="#12239E", width=2.5, shape="spline"),
                        hovertemplate="Indeks %{y:.2f}<extra></extra>")
        fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False), xaxis=dict(dtick=1))
        st.plotly_chart(tata(fig, 330), width="stretch")
    with b:
        judul_visual("Kunjungan per Jenis Kapal per Tahun")
        g = jk.groupby(["year", "jenis"])["kunjungan"].sum().reset_index()
        fig = go.Figure()
        for j in JENIS.values():
            d = g[g["jenis"] == j]
            fig.add_bar(x=d["year"].astype(str), y=d["kunjungan"], name=j, marker_color=WARNA_JENIS[j], hovertemplate=j + ": %{y:,}<extra></extra>")
        fig.update_layout(barmode="stack", legend_traceorder="normal")
        st.plotly_chart(tata(fig, 330), width="stretch")

    c, d, e = st.columns([1.2, 1.3, 0.8])
    with c:
        judul_visual("Estimasi Impor dan Ekspor per Jenis Kapal (ton)")
        g = jk.groupby("jenis")[["impor", "ekspor"]].sum().sort_values("impor")
        fig = go.Figure()
        fig.add_bar(y=g.index, x=g["ekspor"], name="Ekspor (ton)", orientation="h", marker_color="#12239E", hovertemplate="%{x:,.0f} ton")
        fig.add_bar(y=g.index, x=g["impor"], name="Impor (ton)", orientation="h", marker_color="#118DFF", hovertemplate="%{x:,.0f} ton")
        fig.update_layout(barmode="group", legend_traceorder="reversed")
        st.plotly_chart(tata(fig, 330), width="stretch")
    with d:
        judul_visual("Komposisi Jenis Kapal per Pelabuhan (% kunjungan)")
        p = jk.pivot_table(index="portname", columns="jenis", values="kunjungan", aggfunc="sum")[list(JENIS.values())]
        p.loc["Total"] = p.sum()
        p = p.div(p.sum(axis=1), axis=0)
        p["Total"] = 1.0
        p.index.name = "Pelabuhan"
        st.dataframe(p.style.format("{:.1%}"), width="stretch")
    with e:
        leb, normal = f[f["sekitar_lebaran"]]["portcalls"].mean(), f[~f["sekitar_lebaran"]]["portcalls"].mean()
        dampak = f"{(leb - normal) / normal:.1%}" if pd.notna(leb) and normal else "-"
        st.markdown("**Dampak Periode Lebaran terhadap Kunjungan**")
        kartu("Dampak Lebaran %", dampak)
        st.caption("Rata-rata kapal per hari pada ±7 hari dari Idul Fitri dibanding hari biasa.")
        st.markdown("**Kunjungan pada Akhir Pekan**")
        kartu("Kunjungan Akhir Pekan", singkat(f[f["akhir_pekan"]]["portcalls"].sum()))


st.markdown(
    "<h3 style='margin-bottom:0'>Dashboard Aktivitas Pelabuhan Indonesia 2021–2025</h3>"
    "<span style='color:#666'>Tanjung Priok, Surabaya, Belawan, Makassar · Sumber data: IMF PortWatch · Kelompok 14</span>",
    unsafe_allow_html=True,
)
halaman = st.navigation(
    [st.Page(ringkasan, title="Ringkasan", url_path="ringkasan", default=True),
     st.Page(perbandingan, title="Perbandingan Pelabuhan", url_path="perbandingan"),
     st.Page(pola_waktu, title="Pola Waktu dan Jenis Kapal", url_path="pola-waktu")],
    position="top",
)
halaman.run()
