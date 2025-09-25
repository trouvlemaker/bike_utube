import os
import pandas as pd
import streamlit as st


DATA_PATH = "./bike_utube/data/cod_summaries_tagged.csv"


def load_data(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        st.warning("분석 파일이 아직 없습니다. 먼저 노트북을 실행해 CSV를 생성하세요.")
        return pd.DataFrame()
    # cp949 기본, 실패 시 utf-8-sig 시도
    try:
        return pd.read_csv(path, encoding="cp949")
    except Exception:
        return pd.read_csv(path, encoding="utf-8-sig")


def main():
    st.set_page_config(page_title="Last-mile YouTube Insights", layout="wide")
    st.title("라스트마일 유튜브 트렌드 리서치 대시보드")

    df = load_data(DATA_PATH)
    if df.empty:
        st.stop()

    # 기본 필터: 기간/브랜드/키워드 일부
    st.sidebar.header("필터")
    brand_col = "channelTitle" if "channelTitle" in df.columns else None
    month_col = None
    if "publishTime" in df.columns:
        try:
            df["publish_dt"] = pd.to_datetime(df["publishTime"], errors="coerce")
            df["publish_month"] = df["publish_dt"].dt.to_period("M").astype(str)
            month_col = "publish_month"
        except Exception:
            pass

    brands = sorted(df[brand_col].dropna().unique().tolist()) if brand_col else []
    months = sorted(df[month_col].dropna().unique().tolist()) if month_col else []

    sel_brands = st.sidebar.multiselect("채널(브랜드)", brands, default=brands[:5] if brands else [])
    sel_months = st.sidebar.multiselect("업로드 월", months, default=months[-6:] if len(months) > 6 else months)
    keyword = st.sidebar.text_input("설명/요약/자막 키워드 포함", "")

    fdf = df.copy()
    if sel_brands and brand_col:
        fdf = fdf[fdf[brand_col].isin(sel_brands)]
    if sel_months and month_col:
        fdf = fdf[fdf[month_col].isin(sel_months)]
    if keyword:
        cols = [c for c in ["description", "subtitle"] + [c for c in fdf.columns if str(c).startswith("Denser_Summary_")]]
        cols = [c for c in cols if c in fdf.columns]
        if cols:
            mask = False
            for c in cols:
                mask = mask | fdf[c].fillna("").str.contains(keyword, case=False, na=False)
            fdf = fdf[mask]

    # KPI 카드
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("동영상 수", len(fdf))
    with c2:
        st.metric("총 조회수", int(pd.to_numeric(fdf.get("viewCount", 0), errors="coerce").fillna(0).sum()))
    with c3:
        st.metric("평균 좋아요", float(pd.to_numeric(fdf.get("likeCount", 0), errors="coerce").fillna(0).mean()))
    with c4:
        if "sentimental_scale" in fdf.columns:
            st.metric("평균 감성", round(pd.to_numeric(fdf["sentimental_scale"], errors="coerce").fillna(0).mean(), 2))
        else:
            st.metric("평균 감성", "-")

    # 월별 업로드/조회 추이
    if month_col:
        g = fdf.groupby(month_col).agg(
            videos=("videoId", "count"),
            views=("viewCount", lambda s: pd.to_numeric(s, errors="coerce").fillna(0).sum()),
            like_avg=("likeCount", lambda s: pd.to_numeric(s, errors="coerce").fillna(0).mean()),
        ).reset_index()
        st.subheader("월별 업로드/조회 추이")
        st.line_chart(g.set_index(month_col)[["videos", "views"]])

    # 테이블 미리보기
    st.subheader("상세 테이블")
    show_cols = [c for c in ["publishTime", "channelTitle", "title", "url", "viewCount", "likeCount", "sentiment", "sentimental_scale"] if c in fdf.columns]
    st.dataframe(fdf[show_cols].head(100))

    # 다운로드
    st.download_button(
        label="CSV 다운로드",
        data=fdf.to_csv(index=False).encode("utf-8-sig"),
        file_name="lastmile_youtube_insights.csv",
        mime="text/csv",
    )


if __name__ == "__main__":
    main()



