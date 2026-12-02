
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import matplotlib.pyplot as plt
from wordcloud import WordCloud
import re
import os

# --------------------------------------------------
# SAYFA AYARLARI
# --------------------------------------------------

st.set_page_config(
    page_title="YouTube Trending Analysis",
    page_icon="▶️",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #10141c;
    color: white;
}
[data-testid="stMetric"] {
    background-color: #1c2533;
    padding: 18px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

st.title("▶️ YouTube Trending Videos Analysis")
st.write("YouTube trend videolarının popülerlik ve kullanıcı etkileşimi analizi.")

# --------------------------------------------------
# VERİ YÜKLEME
# --------------------------------------------------

uploaded_file = st.sidebar.file_uploader("CSV dosyasını yükle", type=["csv"])

@st.cache_data
def load_data(file):
    if file is not None:
        return pd.read_csv(file)
    if os.path.exists("USvideos"
    ".csv"):
        return pd.read_csv("USvideos.csv")
    return None

df = load_data(uploaded_file)

if df is None:
    st.warning("USvideos.csv dosyasını proje klasörüne koy veya sol menüden yükle.")
    st.stop()

# Sütun isimlerini standartlaştır
rename_columns = {
    "view_count": "views",
    "like_count": "likes",
    "channelTitle": "channel_title",
    "comment_count": "comment_count",
    "title": "title"
}
df = df.rename(columns=rename_columns)

required = ["title", "views", "likes", "comment_count", "channel_title"]

missing = [col for col in required if col not in df.columns]
if missing:
    st.error(f"Veri setinde bulunamayan sütunlar: {missing}")
    st.write("Mevcut sütunlar:", df.columns.tolist())
    st.stop()

# Sayısal sütunlar
for col in ["views", "likes", "comment_count"]:
    df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

# Kategori sütunu
if "category_name" not in df.columns:
    if "categoryId" in df.columns:
        df["category_name"] = df["categoryId"].astype(str)
    elif "category_id" in df.columns:
        df["category_name"] = df["category_id"].astype(str)
    else:
        df["category_name"] = "Unknown"

df["category_name"] = df["category_name"].fillna("Unknown").astype(str)

# Başlık özellikleri
df["title"] = df["title"].fillna("").astype(str)
df["title_length"] = df["title"].str.len()

def contains_capitalized_word(s):
    return any(word.isupper() and len(word) > 1 for word in str(s).split())

df["contains_capitalized"] = df["title"].apply(contains_capitalized_word)

# Beğeni oranı
df["like_ratio"] = (
    df["likes"] / df["views"].replace(0, 1)
) * 100

df["like_category"] = df["like_ratio"].apply(
    lambda x: "Beğeni Oranı %5 Altı" if x < 5 else "Beğeni Oranı %5 ve Üstü"
)

# --------------------------------------------------
# FİLTRELER
# --------------------------------------------------

st.sidebar.header("Filtreler")

categories = sorted(df["category_name"].dropna().unique())

selected_categories = st.sidebar.multiselect(
    "Kategoriler",
    categories,
    default=categories
)

channels = sorted(df["channel_title"].dropna().unique())

selected_channels = st.sidebar.multiselect(
    "Kanallar",
    channels
)

filtered_df = df[df["category_name"].isin(selected_categories)].copy()

if selected_channels:
    filtered_df = filtered_df[
        filtered_df["channel_title"].isin(selected_channels)
    ]

if filtered_df.empty:
    st.warning("Seçilen filtrelere uygun veri bulunamadı.")
    st.stop()

# --------------------------------------------------
# KPI KARTLARI
# --------------------------------------------------

col1, col2, col3, col4 = st.columns(4)

col1.metric("Toplam Video", f"{len(filtered_df):,}")
col2.metric("Toplam Görüntülenme", f"{filtered_df['views'].sum():,.0f}")
col3.metric("Toplam Beğeni", f"{filtered_df['likes'].sum():,.0f}")
col4.metric("Toplam Yorum", f"{filtered_df['comment_count'].sum():,.0f}")

st.divider()

# --------------------------------------------------
# 1. BAŞLIKTA BÜYÜK HARFLİ KELİME ANALİZİ
# --------------------------------------------------

st.subheader("1. Başlıklarda Büyük Harf Kullanımı")

capitalized_counts = filtered_df["contains_capitalized"].value_counts()
capitalized_counts.index = capitalized_counts.index.map({
    True: "Büyük Harfli Kelime Var",
    False: "Büyük Harfli Kelime Yok"
})

fig = px.pie(
    values=capitalized_counts.values,
    names=capitalized_counts.index,
    title="Video Başlıklarında Büyük Harf Kullanımı",
    template="plotly_dark"
)
st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# 2. BAŞLIK UZUNLUĞU HISTOGRAM
# --------------------------------------------------

st.subheader("2. Video Başlıklarının Uzunluğu")

fig = px.histogram(
    filtered_df,
    x="title_length",
    nbins=30,
    title="Başlık Uzunluğu Dağılımı",
    template="plotly_dark"
)
st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# 3. BAŞLIK UZUNLUĞU VE GÖRÜNTÜLENME
# --------------------------------------------------

st.subheader("3. Başlık Uzunluğu ve Görüntülenme İlişkisi")

fig = px.scatter(
    filtered_df,
    x="title_length",
    y="views",
    title="Başlık Uzunluğu vs Görüntülenme",
    template="plotly_dark",
    hover_data=["title"]
)
st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# 4. KORELASYON HEATMAP
# --------------------------------------------------

st.subheader("4. Sayısal Değişkenlerin Korelasyonu")

corr = filtered_df.select_dtypes(include="number").corr().abs()

fig = px.imshow(
    corr,
    text_auto=".2f",
    color_continuous_scale="Viridis",
    title="Korelasyon Heatmap",
    template="plotly_dark"
)
st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# 5. WORDCLOUD
# --------------------------------------------------

st.subheader("5. Video Başlıklarında En Sık Kullanılan Kelimeler")

title_words = " ".join(filtered_df["title"].dropna().astype(str))

if title_words.strip():
    wordcloud = WordCloud(
        width=1400,
        height=600,
        background_color="#10141c",
        colormap="viridis",
        max_words=150
    ).generate(title_words)

    fig, ax = plt.subplots(figsize=(14, 6))
    fig.patch.set_facecolor("#10141c")
    ax.imshow(wordcloud, interpolation="bilinear")
    ax.axis("off")
    st.pyplot(fig)
    plt.close(fig)

# --------------------------------------------------
# 6. KATEGORİYE GÖRE TOPLAM GÖRÜNTÜLENME
# --------------------------------------------------

st.subheader("6. Kategorilere Göre Toplam Görüntülenme")

category_views = (
    filtered_df.groupby("category_name")["views"]
    .sum()
    .sort_values(ascending=False)
    .reset_index()
)

fig = px.bar(
    category_views,
    x="category_name",
    y="views",
    color="views",
    title="Kategorilere Göre Toplam Görüntülenme",
    template="plotly_dark"
)
st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# 7. KATEGORİYE GÖRE ORTALAMA GÖRÜNTÜLENME
# --------------------------------------------------

st.subheader("7. Kategorilere Göre Ortalama Görüntülenme")

category_avg = (
    filtered_df.groupby("category_name")["views"]
    .mean()
    .sort_values(ascending=False)
    .reset_index()
)

fig = px.bar(
    category_avg,
    x="category_name",
    y="views",
    color="views",
    title="Kategorilere Göre Ortalama Görüntülenme",
    template="plotly_dark"
)
st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# 8. EN ÇOK TREND VİDEOSU OLAN 10 KANAL
# --------------------------------------------------

st.subheader("8. En Çok Trend Videosu Olan 10 Kanal")

top_channels = (
    filtered_df["channel_title"]
    .value_counts()
    .head(10)
    .reset_index()
)

top_channels.columns = ["channel_title", "video_count"]

fig = px.bar(
    top_channels,
    x="video_count",
    y="channel_title",
    orientation="h",
    title="En Çok Trend Videosu Olan 10 Kanal",
    template="plotly_dark"
)
st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# 9. TOPLAM GÖRÜNTÜLENMEYE GÖRE EN POPÜLER 10 KANAL
# --------------------------------------------------

st.subheader("9. Toplam Görüntülenmeye Göre En Popüler 10 Kanal")

channel_views = (
    filtered_df.groupby("channel_title")["views"]
    .sum()
    .sort_values(ascending=False)
    .head(10)
    .reset_index()
)

fig = px.bar(
    channel_views,
    x="views",
    y="channel_title",
    orientation="h",
    title="En Popüler 10 Kanal",
    template="plotly_dark"
)
st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# 10. GÖRÜNTÜLENME VE BEĞENİ İLİŞKİSİ
# --------------------------------------------------

st.subheader("10. Görüntülenme ve Beğeni İlişkisi")

fig = px.scatter(
    filtered_df,
    x="views",
    y="likes",
    color="category_name",
    hover_name="title",
    title="Görüntülenme vs Beğeni",
    template="plotly_dark"
)
st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# 11. BEĞENİ ORANI ANALİZİ
# --------------------------------------------------

st.subheader("11. Beğeni Oranı Analizi")

like_counts = filtered_df["like_category"].value_counts().reset_index()
like_counts.columns = ["like_category", "count"]

fig = px.pie(
    like_counts,
    names="like_category",
    values="count",
    title="Beğeni Oranı %5 Altı ve Üstü",
    template="plotly_dark"
)
st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# 12. SUNBURST
# --------------------------------------------------

st.subheader("12. Kategori ve Beğeni Oranı Sunburst Grafiği")

sunburst_df = (
    filtered_df.groupby(["category_name", "like_category"])
    .size()
    .reset_index(name="video_count")
)

fig = px.sunburst(
    sunburst_df,
    path=["category_name", "like_category"],
    values="video_count",
    title="Kategori ve Beğeni Oranı Dağılımı",
    template="plotly_dark"
)
st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# 13. VIOLIN PLOT
# --------------------------------------------------

st.subheader("13. Kategorilere Göre Görüntülenme Dağılımı - Violin Plot")

violin_df = filtered_df[filtered_df["views"] > 0].copy()

fig = px.violin(
    violin_df,
    x="category_name",
    y="views",
    log_y=True,
    box=True,
    title="Kategorilere Göre Görüntülenme Dağılımı",
    template="plotly_dark"
)
st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# 14. BOX PLOT
# --------------------------------------------------

st.subheader("14. Kategorilere Göre Görüntülenme Dağılımı - Boxplot")

fig = px.box(
    violin_df,
    x="category_name",
    y="views",
    log_y=True,
    title="Kategorilere Göre Görüntülenme Boxplot",
    template="plotly_dark"
)
st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# 15. INTERACTIVE BUBBLE SCATTER
# --------------------------------------------------

st.subheader("15. İnteraktif Video Etkileşim Grafiği")

fig = px.scatter(
    filtered_df,
    x="views",
    y="likes",
    size="comment_count",
    color="category_name",
    hover_name="title",
    title="Görüntülenme, Beğeni ve Yorum İlişkisi",
    template="plotly_dark",
    size_max=35
)
st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# VERİ TABLOSU
# --------------------------------------------------

st.divider()
st.subheader("Filtrelenmiş Video Verileri")
st.dataframe(filtered_df, use_container_width=True)

st.caption("YouTube Trending Videos Analysis")
