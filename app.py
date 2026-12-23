import streamlit as st
import pandas as pd
import plotly.express as px
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

# --- 1. PAGE CONFIG ---
st.set_page_config(page_title="Dashboard Kesehatan Jatim 2025", page_icon="🏥", layout="wide")
st.title("🏥 Dashboard Rumah Sakit & Tenaga Kesehatan Jawa Timur 2025")
st.caption("Rasio tenaga kesehatan per 100.000 penduduk • Sumber: Profil Kesehatan Jatim, BPS, & SATUSEHAT SDMK")
st.info(
    "**🎯 Tujuan Dashboard:** Memetakan sebaran fasilitas rumah sakit (RSU & RSK) serta menganalisis "
    "perbandingan rasio tenaga kesehatan (Perawat, Bidan, Kesmas, Kefarmasian, dan Dokter Spesialis) "
    "per 100.000 penduduk di 38 kabupaten/kota Jawa Timur untuk mengidentifikasi kesenjangan layanan kesehatan."
)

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
# aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
SHEET_ID = "1THrO6CmCst3ES5RC-rprX-V6lqYwOy8CMPeFVBAnEY0"

def read_gsheet(sheet_name):
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet={sheet_name}"
    return pd.read_csv(url)

@st.cache_data(ttl=600)
def load_data():
    df_kab = read_gsheet("kabupaten_kota")
    df_rasio = read_gsheet("rasio_spesialis")
    df_kelompok = read_gsheet("kelompok_spesialis")
    df_detail = read_gsheet("spesialis_detail_long")

    # Normalisasi nama wilayah agar penggabungan (merge) antar tabel akurat
    df_kab["key_nama"] = df_kab["nama"].str.upper().str.strip()
    df_rasio["key_nama"] = df_rasio["kabupaten_kota"].str.upper().str.strip()
    df_kelompok["key_nama"] = df_kelompok["kabupaten_kota"].str.upper().str.strip()
    df_detail["key_nama"] = df_detail["kabupaten_kota"].str.upper().str.strip()

    # Ambil hanya kolom SATUSEHAT dari tabel rasio_spesialis (tanpa kolom Dinkes)
    cols_keep = [
        c for c in [
            "key_nama",
            "dokter_spesialis_satusehat",
            "rasio_per_1000_satusehat",
            "peringkat_satusehat",
        ] if c in df_rasio.columns
    ]
    df_master = pd.merge(
        df_kab,
        df_rasio[cols_keep],
        on="key_nama",
        how="left",
    )

    # Konversi seluruh rasio dari per 1.000 penduduk menjadi per 100.000 penduduk (dikali 100)
    kolom_rasio = [
        "rasio_perawat",
        "rasio_bidan",
        "rasio_kesmas",
        "rasio_kefarmasian",
        "rasio_per_1000_satusehat",
    ]
    for col in kolom_rasio:
        if col in df_master.columns:
            df_master[col] = pd.to_numeric(df_master[col], errors="coerce") * 100

    # Tambahkan kolom rata-rata gabungan 5 nakes untuk mode "Semua Tenaga Kesehatan"
    df_master["rata_rata_semua_nakes"] = df_master[kolom_rasio].mean(axis=1)

    # Tambahkan koordinat lat/lon untuk peta
    df_master["lat"] = df_master["key_nama"].map(lambda x: KOORDINAT_JATIM.get(x, (None, None))[0])
    df_master["lon"] = df_master["key_nama"].map(lambda x: KOORDINAT_JATIM.get(x, (None, None))[1])

    # Otomatis buat kolom 'kategori' (Kota vs Kabupaten) dari 'nama'
    df_master["kategori"] = df_master["nama"].apply(
        lambda x: "Kota" if "kota" in str(x).lower() else "Kabupaten"
    )
    df_master["total_rs"] = df_master["jumlah_rs_umum"] + df_master["jumlah_rs_khusus"]

    return df_master, df_kelompok, df_detail

try:
    df, df_kelompok, df_detail = load_data()
except Exception as e:
    st.error(
        f"Gagal memuat data dari Google Sheets. Pastikan SHEET_ID sudah benar, "
        f"akses berbagi sudah 'Anyone with the link (Viewer)', dan nama 4 tab sesuai "
        f"(kabupaten_kota, rasio_spesialis, kelompok_spesialis, spesialis_detail_long).\n\nDetail error: {e}"
    )
    st.stop()

# --- 4. SIDEBAR FILTERS ---
st.sidebar.header("Filter Dashboard")

nakes_options = {
    "Semua Tenaga Kesehatan (Perbandingan)": "ALL",
    "Perawat": "rasio_perawat",
    "Bidan": "rasio_bidan",
    "Kesmas": "rasio_kesmas",
    "Kefarmasian": "rasio_kefarmasian",
    "Dokter Spesialis (SATUSEHAT)": "rasio_per_1000_satusehat",
}
selected_label = st.sidebar.selectbox("Pilih Tenaga Kesehatan", list(nakes_options.keys()))
selected_col = nakes_options[selected_label]
is_compare_all = selected_col == "ALL"

# Untuk grafik tunggal seperti peta & scatter plot saat mode "Semua", gunakan rata-rata gabungan
active_metric_col = "rata_rata_semua_nakes" if is_compare_all else selected_col
active_metric_label = "Rata-rata 5 Nakes" if is_compare_all else selected_label

label_map_nakes = {
    "rasio_perawat": "Perawat",
    "rasio_bidan": "Bidan",
    "rasio_kesmas": "Kesmas",
    "rasio_kefarmasian": "Kefarmasian",
    "rasio_per_1000_satusehat": "Spesialis (SATUSEHAT)",
}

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
filtered_detail = df_detail[df_detail["key_nama"].isin(key_selected)]

if filtered_df.empty:
    st.warning("Tidak ada data yang sesuai dengan filter yang dipilih.")
    st.stop()

# --- 5. KPI CARDS ---
total_rsu = int(filtered_df["jumlah_rs_umum"].sum())
total_rsk = int(filtered_df["jumlah_rs_khusus"].sum())
total_rs = total_rsu + total_rsk
avg_nakes = filtered_df[active_metric_col].mean()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total RSU", f"{total_rsu:,}")
col2.metric("Total RSK", f"{total_rsk:,}")
col3.metric("Total Rumah Sakit", f"{total_rs:,}")
if is_compare_all:
    col4.metric("Rata-rata 5 Nakes", f"{avg_nakes:.2f}", "per 100.000 penduduk")
else:
    col4.metric(f"Rata-rata {selected_label}", f"{avg_nakes:.2f}", "per 100.000 penduduk")

st.divider()

# --- 6. TABS NAVIGASI ---
tab_peta, tab1, tab2, tab_kmeans, tab3 = st.tabs([
    "🗺️ Peta Penyebaran",
    "📊 Peringkat, RS & Korelasi",
    "🩺 Sebaran Dokter Spesialis",
    "🧩 Segmentasi Wilayah (K-Means)",
    "📋 Tabel Data Lengkap",
])

# --- TAB PETA PENYEBARAN ---
with tab_peta:
    st.subheader(f"Peta Penyebaran Rasio {active_metric_label} & Fasilitas Rumah Sakit")
    st.caption(
        "Ukuran titik = Total Rumah Sakit (RSU + RSK) • "
        f"Warna titik = Rasio {active_metric_label} per 100.000 Penduduk"
    )

    map_df = filtered_df.dropna(subset=["lat", "lon"]).copy()

    hover_cols = {
        "lat": False,
        "lon": False,
        "kategori": True,
        "jumlah_penduduk": ":,",
        "jumlah_rs_umum": True,
        "jumlah_rs_khusus": True,
        "total_rs": True,
    }
    if is_compare_all:
        hover_cols.update({
            "rasio_perawat": ":.2f",
            "rasio_bidan": ":.2f",
            "rasio_kesmas": ":.2f",
            "rasio_kefarmasian": ":.2f",
            "rasio_per_1000_satusehat": ":.2f",
            "rata_rata_semua_nakes": ":.2f",
        })
    else:
        hover_cols[active_metric_col] = ":.2f"

    fig_map = px.scatter_map(
        map_df,
        lat="lat",
        lon="lon",
        size="total_rs",
        color=active_metric_col,
        hover_name="nama",
        hover_data=hover_cols,
        color_continuous_scale="Turbo",
        size_max=40,
        zoom=7,
        center={"lat": -7.65, "lon": 112.75},
        map_style="open-street-map",
        labels={active_metric_col: f"Rasio {active_metric_label} (per 100rb)", "total_rs": "Total RS"},
        height=600,
    )
    fig_map.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0})
    st.plotly_chart(fig_map, use_container_width=True)

with tab1:
    # --- MODE PERBANDINGAN SEMUA NAKES ---
    if is_compare_all:
        st.subheader("Perbandingan Seluruh Tenaga Kesehatan (per 100.000 Penduduk)")
        compare_all_df = filtered_df[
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
            value_name="Rasio per 100.000 Penduduk",
        )
        compare_all_df["Tenaga Kesehatan"] = compare_all_df["Tenaga Kesehatan"].map(label_map_nakes)

        if len(selected_regions) >= 1 and len(selected_regions) <= 6:
            fig_all = px.bar(
                compare_all_df,
                x="Tenaga Kesehatan",
                y="Rasio per 100.000 Penduduk",
                color="nama",
                barmode="group",
                text_auto=".2f",
                labels={"nama": "Wilayah"},
                height=460,
            )
        else:
            fig_all = px.bar(
                compare_all_df,
                x="nama",
                y="Rasio per 100.000 Penduduk",
                color="Tenaga Kesehatan",
                barmode="group",
                labels={"nama": "Kabupaten/Kota"},
                height=500,
            )
            fig_all.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig_all, use_container_width=True)

        st.markdown("**Ringkasan Rata-Rata per Jenis Tenaga Kesehatan (per 100.000 Penduduk)**")
        avg_all_df = pd.DataFrame({
            "Tenaga Kesehatan": list(label_map_nakes.values()),
            "Rata-rata": [filtered_df[c].mean() for c in label_map_nakes.keys()],
            "Tertinggi": [filtered_df[c].max() for c in label_map_nakes.keys()],
            "Wilayah Tertinggi": [filtered_df.loc[filtered_df[c].idxmax(), "nama"] for c in label_map_nakes.keys()],
            "Terendah": [filtered_df[c].min() for c in label_map_nakes.keys()],
            "Wilayah Terendah": [filtered_df.loc[filtered_df[c].idxmin(), "nama"] for c in label_map_nakes.keys()],
        })
        avg_all_df[["Rata-rata", "Tertinggi", "Terendah"]] = avg_all_df[["Rata-rata", "Tertinggi", "Terendah"]].round(2)
        st.dataframe(avg_all_df, use_container_width=True, hide_index=True)
        st.divider()

    # --- CHARTS ROW 1 ---
    left_chart, right_chart = st.columns(2)

    with left_chart:
        st.subheader(f"Peringkat Rasio {active_metric_label} (per 100.000 Penduduk)")
        rank_df = filtered_df.sort_values(by=active_metric_col, ascending=True)
        fig_rank = px.bar(
            rank_df,
            x=active_metric_col,
            y="nama",
            orientation="h",
            color="kategori",
            text_auto=".2f",
            height=620,
            labels={"nama": "Kabupaten/Kota", active_metric_col: f"Rasio {active_metric_label} (per 100.000 pddk)"},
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
    st.subheader(f"Korelasi Jumlah Rumah Sakit vs. Rasio {active_metric_label} (per 100.000 Penduduk)")
    fig_scatter = px.scatter(
        filtered_df,
        x="total_rs",
        y=active_metric_col,
        color="kategori",
        hover_name="nama",
        hover_data={
            "jumlah_penduduk": ":,",
            "jumlah_rs_umum": True,
            "jumlah_rs_khusus": True,
            active_metric_col: ":.2f",
        },
        size="total_rs",
        labels={
            "total_rs": "Total Rumah Sakit (RSU + RSK)",
            active_metric_col: f"Rasio {active_metric_label} (per 100.000 pddk)",
        },
        height=450,
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

    # --- REGION COMPARISON (SAAT MEMILIH >= 2 WILAYAH DI MODE SATUAN) ---
    if not is_compare_all and len(selected_regions) >= 2:
        st.divider()
        st.subheader("Perbandingan Tenaga Kesehatan Antar Wilayah Terpilih (per 100.000 Penduduk)")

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
            value_name="Rasio per 100.000 Penduduk",
        )
        compare_df["Tenaga Kesehatan"] = compare_df["Tenaga Kesehatan"].map(label_map_nakes)

        fig_compare = px.bar(
            compare_df,
            x="Tenaga Kesehatan",
            y="Rasio per 100.000 Penduduk",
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

    row_max = filtered_df.loc[filtered_df[active_metric_col].idxmax()]
    row_min = filtered_df.loc[filtered_df[active_metric_col].idxmin()]
    rs_max = filtered_df.loc[filtered_df["total_rs"].idxmax()]
    rs_min = filtered_df.loc[filtered_df["total_rs"].idxmin()]
    selisih_rasio = row_max[active_metric_col] - row_min[active_metric_col]
    above_avg = (filtered_df[active_metric_col] >= avg_nakes).sum()
    below_avg = (filtered_df[active_metric_col] < avg_nakes).sum()

    if len(filtered_df) >= 2 and filtered_df["total_rs"].std() > 0 and filtered_df[active_metric_col].std() > 0:
        corr_val = filtered_df["total_rs"].corr(filtered_df[active_metric_col])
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
            f"* **Rasio {active_metric_label} tertinggi:** **{row_max['nama']}** (`{row_max[active_metric_col]:.2f}` per 100.000 penduduk), "
            f"unggul **`{selisih_rasio:.2f}` poin** dibanding yang terendah yaitu **{row_min['nama']}** (`{row_min[active_metric_col]:.2f}`).\n"
            f"* **Fasilitas Rumah Sakit terbanyak:** **{rs_max['nama']}** (`{int(rs_max['total_rs'])}` RS: {int(rs_max['jumlah_rs_umum'])} RSU & {int(rs_max['jumlah_rs_khusus'])} RSK), "
            f"sedangkan paling sedikit adalah **{rs_min['nama']}** (`{int(rs_min['total_rs'])}` RS).\n"
            f"* **Rata-rata kelompok terpilih:** `{avg_nakes:.2f}` per 100.000 penduduk ({above_avg} wilayah di atas/sama dengan rata-rata, {below_avg} wilayah di bawah rata-rata)."
        )
    else:
        st.info(
            f"**Ringkasan Umum ({selected_kategori} — {len(filtered_df)} Wilayah):**\n\n"
            f"* **Rasio {active_metric_label} tertinggi** berada di **{row_max['nama']}** (`{row_max[active_metric_col]:.2f}` per 100.000 penduduk), "
            f"sedangkan **terendah** di **{row_min['nama']}** (`{row_min[active_metric_col]:.2f}`) — terdapat kesenjangan sebesar **`{selisih_rasio:.2f}` poin**.\n"
            f"* **Sebaran terhadap rata-rata (`{avg_nakes:.2f}`):** Sebanyak **{above_avg} wilayah** berada di atas atau sama dengan rata-rata, "
            f"dan **{below_avg} wilayah** masih berada di bawah rata-rata.\n"
            f"* **Jumlah Rumah Sakit terbanyak** dimiliki oleh **{rs_max['nama']}** (`{int(rs_max['total_rs'])}` RS), "
            f"dan paling sedikit di **{rs_min['nama']}** (`{int(rs_min['total_rs'])}` RS).\n"
            f"* **Pola Korelasi (Scatter Plot):** Hubungan antara Total Rumah Sakit dan Rasio {active_metric_label} bersifat **{corr_desc}**."
        )

with tab2:
    st.subheader("Rasio Dokter Spesialis per 100.000 Penduduk (Data SATUSEHAT)")
    df_plot_spes = filtered_df.sort_values("rasio_per_1000_satusehat", ascending=False)
    fig_spes_rasio = px.bar(
        df_plot_spes,
        x="nama",
        y="rasio_per_1000_satusehat",
        color="kategori",
        text_auto=".2f",
        labels={"nama": "Kabupaten/Kota", "rasio_per_1000_satusehat": "Rasio per 100.000 Penduduk"},
        height=420,
    )
    fig_spes_rasio.update_layout(xaxis_tickangle=-45)
    st.plotly_chart(fig_spes_rasio, use_container_width=True)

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

# --- TAB SEGMENTASI WILAYAH (K-MEANS) ---
with tab_kmeans:
    st.subheader("🧩 Segmentasi Wilayah Menggunakan K-Means Clustering")
    st.caption(
        "Mengelompokkan 38 Kabupaten/Kota Jawa Timur berdasarkan kemiripan rasio tenaga kesehatan "
        "(per 100.000 penduduk) dan total fasilitas rumah sakit setelah proses standardisasi (StandardScaler)."
    )

    k_clusters = st.slider("Pilih Jumlah Klaster (k)", min_value=2, max_value=5, value=3, step=1)

    fitur_kmeans = [
        "rasio_perawat",
        "rasio_bidan",
        "rasio_kesmas",
        "rasio_kefarmasian",
        "rasio_per_1000_satusehat",
        "total_rs",
    ]
    cluster_df = df.dropna(subset=fitur_kmeans).copy()

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(cluster_df[fitur_kmeans])

    kmeans = KMeans(n_clusters=k_clusters, random_state=42, n_init=10)
    cluster_df["cluster_raw"] = kmeans.fit_predict(X_scaled)

    # Urutkan nomor klaster berdasarkan rata-rata gabungan (dari terendah ke tertinggi)
    cluster_score = cluster_df.groupby("cluster_raw")[fitur_kmeans].mean().mean(axis=1).sort_values()
    rank_map = {old_id: new_id for new_id, old_id in enumerate(cluster_score.index)}
    cluster_df["cluster_rank"] = cluster_df["cluster_raw"].map(rank_map)

    nama_klaster_map = {
        2: {0: "Klaster 1 - Rendah", 1: "Klaster 2 - Tinggi"},
        3: {0: "Klaster 1 - Rendah", 1: "Klaster 2 - Sedang", 2: "Klaster 3 - Tinggi"},
        4: {0: "Klaster 1 - Sangat Rendah", 1: "Klaster 2 - Sedang", 2: "Klaster 3 - Tinggi", 3: "Klaster 4 - Pusat Layanan"},
        5: {0: "Klaster 1 - Sangat Rendah", 1: "Klaster 2 - Rendah", 2: "Klaster 3 - Sedang", 3: "Klaster 4 - Tinggi", 4: "Klaster 5 - Pusat Layanan"},
    }
    cluster_df["Segmen"] = cluster_df["cluster_rank"].map(nama_klaster_map[k_clusters])

    # Visualisasi Peta & Scatter Plot Klaster
    col_map, col_scat = st.columns(2)
    with col_map:
        st.markdown("**Peta Sebaran Klaster K-Means**")
        fig_kmap = px.scatter_map(
            cluster_df.dropna(subset=["lat", "lon"]),
            lat="lat",
            lon="lon",
            color="Segmen",
            size="total_rs",
            hover_name="nama",
            hover_data={
                "lat": False,
                "lon": False,
                "kategori": True,
                "total_rs": True,
                "rasio_perawat": ":.2f",
                "rasio_per_1000_satusehat": ":.2f",
            },
            category_orders={"Segmen": sorted(cluster_df["Segmen"].unique())},
            size_max=35,
            zoom=6.8,
            center={"lat": -7.65, "lon": 112.75},
            map_style="open-street-map",
            height=450,
        )
        fig_kmap.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0}, legend=dict(orientation="h", y=-0.05))
        st.plotly_chart(fig_kmap, use_container_width=True)

    with col_scat:
        st.markdown(f"**Visualisasi Klaster: Total RS vs Rasio {active_metric_label}**")
        fig_kscat = px.scatter(
            cluster_df,
            x="total_rs",
            y=active_metric_col,
            color="Segmen",
            size="total_rs",
            hover_name="nama",
            hover_data={"kategori": True, active_metric_col: ":.2f", "total_rs": True},
            category_orders={"Segmen": sorted(cluster_df["Segmen"].unique())},
            labels={
                "total_rs": "Total Rumah Sakit (RSU + RSK)",
                active_metric_col: f"Rasio {active_metric_label} (per 100.000 pddk)",
            },
            height=450,
        )
        fig_kscat.update_layout(legend=dict(orientation="h", y=-0.15))
        st.plotly_chart(fig_kscat, use_container_width=True)

    # Ringkasan Profil Rata-rata per Klaster
    st.markdown("**Profil Rata-Rata Setiap Klaster**")
    profil_df = (
        cluster_df.groupby("Segmen")[fitur_kmeans]
        .mean()
        .round(2)
        .reset_index()
    )
    jumlah_anggota = cluster_df.groupby("Segmen")["nama"].count().reset_index(name="Jumlah Wilayah")
    profil_df = pd.merge(jumlah_anggota, profil_df, on="Segmen")
    profil_df = profil_df.rename(columns={
        "rasio_perawat": "Perawat",
        "rasio_bidan": "Bidan",
        "rasio_kesmas": "Kesmas",
        "rasio_kefarmasian": "Kefarmasian",
        "rasio_per_1000_satusehat": "Spesialis (SATUSEHAT)",
        "total_rs": "Rata-rata RS",
    })
    st.dataframe(profil_df, use_container_width=True, hide_index=True)

    # Daftar Anggota Wilayah per Klaster
    st.markdown("**Daftar Kabupaten/Kota per Klaster**")
    for seg in sorted(cluster_df["Segmen"].unique()):
        anggota = sorted(cluster_df[cluster_df["Segmen"] == seg]["nama"].tolist())
        with st.expander(f"{seg} ({len(anggota)} wilayah)"):
            st.write(", ".join(anggota))

with tab3:
    st.subheader("Data Gabungan Kesehatan Jawa Timur (Rasio per 100.000 Penduduk)")
    st.dataframe(filtered_df, use_container_width=True, hide_index=True)