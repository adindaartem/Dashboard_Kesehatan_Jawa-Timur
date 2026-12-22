import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# --- 1. PAGE CONFIG ---
st.set_page_config(page_title="Dashboard Kesehatan Jatim 2025", page_icon="🏥", layout="wide")
st.title("🏥 Dashboard Rumah Sakit & Tenaga Kesehatan Jawa Timur 2025")
st.caption("Rasio tenaga kesehatan per 1.000 penduduk • Sumber: Profil Kesehatan Jatim, BPS, & SATUSEHAT SDMK")

# --- 2. KAMUS KOORDINAT 38 KABUPATEN/KOTA JAWA TIMUR ---
KOORDINAT_JATIM = {
    "KAB. PACITAN": (-8.1945, 111.1030),
    "KAB. PONOROGO": (-7.8686, 111.4620),
    "KAB. TRENGGALEK": (-8.0500, 111.7000),
    "KAB. TULUNGAGUNG": (-8.0650, 111.9025),
    "KAB. BLITAR": (-8.1300, 112.2200),
    "KAB. KEDIRI": (-7.8167, 112.0167),
    "KAB. MALANG": (-8.1333, 112.5667),
    "KAB. LUMAJANG": (-8.1335, 113.2248),
    "KAB. JEMBER": (-8.1724, 113.7007),
    "KAB. BANYUWANGI": (-8.2192, 114.3691),
    "KAB. BONDOWOSO": (-7.9135, 113.8214),
    "KAB. SITUBONDO": (-7.7063, 114.0098),
    "KAB. PROBOLINGGO": (-7.7764, 113.4167),
    "KAB. PASURUAN": (-7.6453, 112.9075),
    "KAB. SIDOARJO": (-7.4478, 112.7183),
    "KAB. MOJOKERTO": (-7.5500, 112.4333),
    "KAB. JOMBANG": (-7.5468, 112.2331),
    "KAB. NGANJUK": (-7.6051, 111.9035),
    "KAB. MADIUN": (-7.6298, 111.5239),
    "KAB. MAGETAN": (-7.6448, 111.3381),
    "KAB. NGAWI": (-7.4034, 111.4461),
    "KAB. BOJONEGORO": (-7.1502, 111.8817),
    "KAB. TUBAN": (-6.8976, 112.0649),
    "KAB. LAMONGAN": (-7.1167, 112.4167),
    "KAB. GRESIK": (-7.1566, 112.6555),
    "KAB. BANGKALAN": (-7.0455, 112.7351),
    "KAB. SAMPANG": (-7.1872, 113.2394),
    "KAB. PAMEKASAN": (-7.1568, 113.4746),
    "KAB. SUMENEP": (-7.0083, 113.8617),
    "KOTA KEDIRI": (-7.8480, 112.0178),
    "KOTA BLITAR": (-8.0955, 112.1609),
    "KOTA MALANG": (-7.9666, 112.6326),
    "KOTA PROBOLINGGO": (-7.7543, 113.2159),
    "KOTA PASURUAN": (-7.6453, 112.9075),
    "KOTA MOJOKERTO": (-7.4722, 112.4336),
    "KOTA MADIUN": (-7.6298, 111.5239),
    "KOTA SURABAYA": (-7.2575, 112.7521),
    "KOTA BATU": (-7.8712, 112.5269),
}

# --- 3. CONNECT TO GOOGLE SHEETS ---
# crashingoutttt
SHEET_ID = "1THrO6CmCst3ES5RC-rprX-V6lqYwOy8CMPeFVBAnEY0"

def read_gsheet(sheet_name):
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet={sheet_name}"
    return pd.read_csv(url)

@st.cache_data(ttl=600)
def load_data():
    df_kab = read_gsheet("kabupaten_kota")
    df_rasio = read_gsheet("rasio_spesialis")
    df_kelompok = read_gsheet("kelompok_spesialis")
    df_kepeg = read_gsheet("matriks_kepegawaian")
    df_detail = read_gsheet("spesialis_detail_long")

    # Normalisasi nama wilayah agar penggabungan (merge) antar tabel akurat
    df_kab["key_nama"] = df_kab["nama"].str.upper().str.strip()
    df_rasio["key_nama"] = df_rasio["kabupaten_kota"].str.upper().str.strip()
    df_kelompok["key_nama"] = df_kelompok["kabupaten_kota"].str.upper().str.strip()
    df_kepeg["key_nama"] = df_kepeg["kabupaten_kota"].str.upper().str.strip()
    df_detail["key_nama"] = df_detail["kabupaten_kota"].str.upper().str.strip()

    # Gabungkan tabel kabupaten_kota dengan rasio_spesialis
    cols_drop = [c for c in ["id", "kabupaten_kota"] if c in df_rasio.columns]
    df_master = pd.merge(
        df_kab,
        df_rasio.drop(columns=cols_drop),
        on="key_nama",
        how="left",
    )

    # Tambahkan koordinat lat/lon untuk peta
    df_master["lat"] = df_master["key_nama"].map(lambda x: KOORDINAT_JATIM.get(x, (None, None))[0])
    df_master["lon"] = df_master["key_nama"].map(lambda x: KOORDINAT_JATIM.get(x, (None, None))[1])

    # Otomatis buat kolom 'kategori' (Kota vs Kabupaten) dari 'nama'
    df_master["kategori"] = df_master["nama"].apply(
        lambda x: "Kota" if "kota" in str(x).lower() else "Kabupaten"
    )
    df_master["total_rs"] = df_master["jumlah_rs_umum"] + df_master["jumlah_rs_khusus"]

    return df_master, df_kelompok, df_kepeg, df_detail

try:
    df, df_kelompok, df_kepeg, df_detail = load_data()
except Exception as e:
    st.error(
        f"Gagal memuat data dari Google Sheets. Pastikan SHEET_ID sudah benar, "
        f"akses berbagi sudah 'Anyone with the link (Viewer)', dan nama 5 tab sesuai.\n\nDetail error: {e}"
    )
    st.stop()

# --- 4. SIDEBAR FILTERS ---
st.sidebar.header("Filter Dashboard")

nakes_options = {
    "Perawat": "rasio_perawat",
    "Bidan": "rasio_bidan",
    "Kesmas": "rasio_kesmas",
    "Kefarmasian": "rasio_kefarmasian",
    "Dokter Spesialis (SATUSEHAT)": "rasio_per_1000_satusehat",
    "Dokter Spesialis (Dinkes)": "rasio_dinkes",
}
selected_label = st.sidebar.selectbox("Pilih Tenaga Kesehatan", list(nakes_options.keys()))
selected_col = nakes_options[selected_label]

kategori_options = ["Semua"] + sorted(df["kategori"].dropna().unique().tolist())
selected_kategori = st.sidebar.selectbox("Kategori Wilayah", kategori_options)

# Apply category filter first
filtered_df = df.copy()
if selected_kategori != "Semua":
    filtered_df = filtered_df[filtered_df["kategori"] == selected_kategori]

# Region comparison filter (multiselect)
region_options = sorted(filtered_df["nama"].dropna().unique().tolist())
selected_regions = st.sidebar.multiselect(
    "Bandingkan Wilayah (kosongkan = semua)",
    options=region_options,
    default=[],
)

if selected_regions:
    filtered_df = filtered_df[filtered_df["nama"].isin(selected_regions)]

key_selected = filtered_df["key_nama"].tolist()
filtered_kelompok = df_kelompok[df_kelompok["key_nama"].isin(key_selected)]
filtered_kepeg = df_kepeg[df_kepeg["key_nama"].isin(key_selected)]
filtered_detail = df_detail[df_detail["key_nama"].isin(key_selected)]

if filtered_df.empty:
    st.warning("Tidak ada data yang sesuai dengan filter yang dipilih.")
    st.stop()

# --- 5. KPI CARDS ---
total_rsu = int(filtered_df["jumlah_rs_umum"].sum())
total_rsk = int(filtered_df["jumlah_rs_khusus"].sum())
total_rs = total_rsu + total_rsk
avg_nakes = filtered_df[selected_col].mean()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total RSU", f"{total_rsu:,}")
col2.metric("Total RSK", f"{total_rsk:,}")
col3.metric("Total Rumah Sakit", f"{total_rs:,}")
col4.metric(f"Rata-rata {selected_label}", f"{avg_nakes:.2f}", "per 1.000 penduduk")

st.divider()

# --- 6. TABS NAVIGASI ---
tab_peta, tab1, tab2, tab3, tab4 = st.tabs([
    "🗺️ Peta Penyebaran",
    "📊 Peringkat, RS & Korelasi",
    "🩺 Sebaran Dokter Spesialis",
    "🏢 Status Kepegawaian",
    "📋 Tabel Data Lengkap",
])

# --- TAB PETA PENYEBARAN ---
with tab_peta:
    st.subheader(f"Peta Penyebaran Rasio {selected_label} & Fasilitas Rumah Sakit")
    st.caption("Ukuran titik = Total Rumah Sakit (RSU + RSK) • Warna titik = Rasio Tenaga Kesehatan per 1.000 Penduduk")

    map_df = filtered_df.dropna(subset=["lat", "lon"]).copy()

    fig_map = px.scatter_map(
        map_df,
        lat="lat",
        lon="lon",
        size="total_rs",
        color=selected_col,
        hover_name="nama",
        hover_data={
            "lat": False,
            "lon": False,
            "kategori": True,
            "jumlah_penduduk": ":,",
            "jumlah_rs_umum": True,
            "jumlah_rs_khusus": True,
            "total_rs": True,
            selected_col: ":.2f",
        },
        color_continuous_scale="Turbo",
        size_max=40,
        zoom=7,
        center={"lat": -7.65, "lon": 112.75},
        map_style="open-street-map",
        labels={selected_col: f"Rasio {selected_label}", "total_rs": "Total RS"},
        height=600,
    )
    fig_map.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0})
    st.plotly_chart(fig_map, use_container_width=True)

with tab1:
    # --- CHARTS ROW 1 ---
    left_chart, right_chart = st.columns(2)

    with left_chart:
        st.subheader(f"Peringkat Rasio {selected_label} (per 1.000 Penduduk)")
        rank_df = filtered_df.sort_values(by=selected_col, ascending=True)
        fig_rank = px.bar(
            rank_df,
            x=selected_col,
            y="nama",
            orientation="h",
            color="kategori",
            text_auto=".2f",
            height=620,
            labels={"nama": "Kabupaten/Kota", selected_col: f"Rasio {selected_label}"},
        )
        fig_rank.add_vline(
            x=avg_nakes,
            line_dash="dash",
            line_color="red",
            annotation_text=f"Rata-rata: {avg_nakes:.2f}",
        )
        st.plotly_chart(fig_rank, use_container_width=True)

    with right_chart:
        st.subheader("Perbandingan RSU vs. RSK")
        rs_df = filtered_df.sort_values(by="total_rs", ascending=True)
        fig_rs = px.bar(
            rs_df,
            x=["jumlah_rs_umum", "jumlah_rs_khusus"],
            y="nama",
            orientation="h",
            barmode="stack",
            labels={"value": "Jumlah RS", "variable": "Jenis RS", "nama": "Kabupaten/Kota"},
            height=620,
        )
        st.plotly_chart(fig_rs, use_container_width=True)

    # --- CHARTS ROW 2 (SCATTER PLOT) ---
    st.subheader(f"Korelasi Jumlah Rumah Sakit vs. Rasio {selected_label}")
    fig_scatter = px.scatter(
        filtered_df,
        x="total_rs",
        y=selected_col,
        color="kategori",
        hover_name="nama",
        hover_data={
            "jumlah_penduduk": ":,",
            "jumlah_rs_umum": True,
            "jumlah_rs_khusus": True,
            selected_col: ":.2f",
        },
        size="total_rs",
        labels={
            "total_rs": "Total Rumah Sakit (RSU + RSK)",
            selected_col: f"Rasio {selected_label}",
        },
        height=450,
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

    # --- REGION COMPARISON (ALL 4 NAKES + SPESIALIS) ---
    if len(selected_regions) >= 2:
        st.divider()
        st.subheader("Perbandingan Tenaga Kesehatan Antar Wilayah Terpilih")

        compare_df = filtered_df[
            [
                "nama",
                "rasio_perawat",
                "rasio_bidan",
                "rasio_kesmas",
                "rasio_kefarmasian",
                "rasio_per_1000_satusehat",
            ]
        ].melt(
            id_vars="nama",
            var_name="Tenaga Kesehatan",
            value_name="Rasio per 1.000 Penduduk",
        )

        label_map = {
            "rasio_perawat": "Perawat",
            "rasio_bidan": "Bidan",
            "rasio_kesmas": "Kesmas",
            "rasio_kefarmasian": "Kefarmasian",
            "rasio_per_1000_satusehat": "Spesialis (SATUSEHAT)",
        }
        compare_df["Tenaga Kesehatan"] = compare_df["Tenaga Kesehatan"].map(label_map)

        fig_compare = px.bar(
            compare_df,
            x="Tenaga Kesehatan",
            y="Rasio per 1.000 Penduduk",
            color="nama",
            barmode="group",
            text_auto=".2f",
            labels={"nama": "Wilayah"},
            height=420,
        )
        st.plotly_chart(fig_compare, use_container_width=True)

    # --- KESIMPULAN PERBANDINGAN OTOMATIS ---
    st.divider()
    st.subheader("📝 Kesimpulan Perbandingan")

    row_max = filtered_df.loc[filtered_df[selected_col].idxmax()]
    row_min = filtered_df.loc[filtered_df[selected_col].idxmin()]
    rs_max = filtered_df.loc[filtered_df["total_rs"].idxmax()]
    rs_min = filtered_df.loc[filtered_df["total_rs"].idxmin()]
    selisih_rasio = row_max[selected_col] - row_min[selected_col]
    above_avg = (filtered_df[selected_col] >= avg_nakes).sum()
    below_avg = (filtered_df[selected_col] < avg_nakes).sum()

    if len(filtered_df) >= 2 and filtered_df["total_rs"].std() > 0 and filtered_df[selected_col].std() > 0:
        corr_val = filtered_df["total_rs"].corr(filtered_df[selected_col])
        if corr_val >= 0.5:
            corr_desc = f"positif kuat (r = {corr_val:.2f})"
        elif corr_val >= 0.2:
            corr_desc = f"positif lemah hingga sedang (r = {corr_val:.2f})"
        elif corr_val <= -0.5:
            corr_desc = f"negatif kuat (r = {corr_val:.2f})"
        elif corr_val <= -0.2:
            corr_desc = f"negatif lemah hingga sedang (r = {corr_val:.2f})"
        else:
            corr_desc = f"sangat lemah / hampir tidak berkorelasi (r = {corr_val:.2f})"
    else:
        corr_desc = "tidak dapat dihitung (minimal butuh 2 wilayah dengan variasi nilai)"

    if len(selected_regions) >= 2:
        st.info(
            f"**Ringkasan Perbandingan {len(selected_regions)} Wilayah Terpilih:**\n\n"
            f"* **Rasio {selected_label} tertinggi:** **{row_max['nama']}** (`{row_max[selected_col]:.2f}` per 1.000 penduduk), "
            f"unggul **`{selisih_rasio:.2f}` poin** dibanding yang terendah yaitu **{row_min['nama']}** (`{row_min[selected_col]:.2f}`).\n"
            f"* **Fasilitas Rumah Sakit terbanyak:** **{rs_max['nama']}** (`{int(rs_max['total_rs'])}` RS: {int(rs_max['jumlah_rs_umum'])} RSU & {int(rs_max['jumlah_rs_khusus'])} RSK), "
            f"sedangkan paling sedikit adalah **{rs_min['nama']}** (`{int(rs_min['total_rs'])}` RS).\n"
            f"* **Rata-rata kelompok terpilih:** `{avg_nakes:.2f}` per 1.000 penduduk ({above_avg} wilayah di atas/sama dengan rata-rata, {below_avg} wilayah di bawah rata-rata)."
        )
    else:
        st.info(
            f"**Ringkasan Umum ({selected_kategori} — {len(filtered_df)} Wilayah):**\n\n"
            f"* **Rasio {selected_label} tertinggi** berada di **{row_max['nama']}** (`{row_max[selected_col]:.2f}` per 1.000 penduduk), "
            f"sedangkan **terendah** di **{row_min['nama']}** (`{row_min[selected_col]:.2f}`) — terdapat kesenjangan sebesar **`{selisih_rasio:.2f}` poin**.\n"
            f"* **Sebaran terhadap rata-rata (`{avg_nakes:.2f}`):** Sebanyak **{above_avg} wilayah** berada di atas atau sama dengan rata-rata, "
            f"dan **{below_avg} wilayah** masih berada di bawah rata-rata.\n"
            f"* **Jumlah Rumah Sakit terbanyak** dimiliki oleh **{rs_max['nama']}** (`{int(rs_max['total_rs'])}` RS), "
            f"dan paling sedikit di **{rs_min['nama']}** (`{int(rs_min['total_rs'])}` RS).\n"
            f"* **Pola Korelasi (Scatter Plot):** Hubungan antara Total Rumah Sakit dan Rasio {selected_label} bersifat **{corr_desc}**."
        )

with tab2:
    st.subheader("Perbandingan Rasio Dokter Spesialis: SATUSEHAT vs Dinkes")
    df_plot_spes = filtered_df.sort_values("rasio_per_1000_satusehat", ascending=False)
    fig_comp = go.Figure()
    fig_comp.add_trace(go.Bar(
        x=df_plot_spes["nama"],
        y=df_plot_spes["rasio_per_1000_satusehat"],
        name="SATUSEHAT (per 1.000 pddk)",
        marker_color="#1f77b4",
    ))
    fig_comp.add_trace(go.Bar(
        x=df_plot_spes["nama"],
        y=df_plot_spes["rasio_dinkes"],
        name="Dinkes",
        marker_color="#ff7f0e",
    ))
    fig_comp.update_layout(
        barmode="group",
        xaxis_tickangle=-45,
        height=420,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig_comp, use_container_width=True)

    c1, c2 = st.columns([3, 2])
    with c1:
        kolom_spes = [c for c in df_kelompok.columns if c not in ["id", "kabupaten_kota", "total", "key_nama"]]
        sum_spes = filtered_kelompok[kolom_spes].sum().reset_index()
        sum_spes.columns = ["Kelompok Spesialis", "Jumlah"]
        sum_spes["Kelompok Spesialis"] = sum_spes["Kelompok Spesialis"].str.replace("_", " ").str.title()
        sum_spes = sum_spes.sort_values("Jumlah", ascending=False).head(15)
        fig_spes = px.bar(
            sum_spes, x="Jumlah", y="Kelompok Spesialis", orientation="h",
            color="Jumlah", color_continuous_scale="Blues",
            title="Top 15 Kelompok Spesialis",
            height=450,
        )
        fig_spes.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_spes, use_container_width=True)

    with c2:
        st.markdown("**Cari Sebaran Jenis SDMK / Subspesialis**")
        list_sdmk = sorted(filtered_detail["jenis_sdmk"].unique().tolist())
        if list_sdmk:
            pilih_sdmk = st.selectbox("Pilih Spesialis/Subspesialis:", list_sdmk)
            df_sdmk_sub = filtered_detail[filtered_detail["jenis_sdmk"] == pilih_sdmk].sort_values("jumlah", ascending=False)
            st.dataframe(
                df_sdmk_sub[["kabupaten_kota", "jumlah"]].rename(
                    columns={"kabupaten_kota": "Wilayah", "jumlah": "Jumlah"}
                ),
                hide_index=True,
                use_container_width=True,
                height=360,
            )

with tab3:
    st.subheader("Komposisi Status Kepegawaian Dokter Spesialis")
    kolom_kepeg = [c for c in df_kepeg.columns if c not in ["id", "kabupaten_kota", "total", "key_nama"]]
    sum_kepeg = filtered_kepeg[kolom_kepeg].sum().reset_index()
    sum_kepeg.columns = ["Status Kepegawaian", "Jumlah"]
    sum_kepeg = sum_kepeg[sum_kepeg["Jumlah"] > 0].sort_values("Jumlah", ascending=False)
    sum_kepeg["Status Kepegawaian"] = sum_kepeg["Status Kepegawaian"].str.replace("_", " ").str.upper()

    fig_kepeg = px.bar(
        sum_kepeg.head(12),
        x="Status Kepegawaian",
        y="Jumlah",
        text_auto=True,
        color="Jumlah",
        color_continuous_scale="Purples",
        title="Top 12 Status Kepegawaian",
        height=450,
    )
    fig_kepeg.update_layout(xaxis_tickangle=-30)
    st.plotly_chart(fig_kepeg, use_container_width=True)

with tab4:
    st.subheader("Data Gabungan Kesehatan Jawa Timur")
    st.dataframe(filtered_df, use_container_width=True, hide_index=True)