
import streamlit as st
import pandas as pd
import pymysql
import requests
import plotly.express as px
import numpy as np
conn = pymysql.connect(
    host="localhost",
    user="root",
    password="Rudy@1995",
    database="HarvardMuseum"
)
cursor = conn.cursor()

st.title("🏛 Harvard Museum Data Explorer")
st.write("Explore, collect, and visualize Harvard Art Museum artifacts interactively!")


classification = st.selectbox(
    "🎨 Choose a Classification to Collect:",
    ["Coins", "Paintings", "Jewelry", "Drawings", "Sculpture"]
)


if st.button("📥 Collect Data", key="fetch_data_btn"):
    API_KEY = "aaec43d9-d049-4db8-968c-2de5c2411ca3"
    all_records = []

    for page in range(1, 30):  
        url = "https://api.harvardartmuseums.org/object"
        params = {
            "apikey": API_KEY,
            "classification": classification,
            "size": 100,
            "page": page
        }
        response = requests.get(url, params=params)

        if response.status_code != 200:
            st.error(f"API Error: {response.status_code}")
            break

        data = response.json()
        records = data.get("records", [])
        all_records.extend(records)

        if len(records) < 100:
            break

    if len(all_records) == 0:
        st.warning("⚠️ No data fetched. Check your API key or classification.")
    else:
        st.success(f"✅ Fetched {len(all_records)} records for {classification}!")

        
        df = pd.DataFrame(all_records)
        st.session_state['df'] = df  
        st.dataframe(df.head())

        
        df = df.where(pd.notnull(df), None)


if st.button("👁️ Show Data", key="show_data_btn"):
    if 'df' in st.session_state:
        st.dataframe(st.session_state['df'].head(100))
        st.success("✅ Displaying first 100 fetched records!")
    else:
        st.warning("⚠️ Please fetch data first using 'Collect Data'.")


if st.button("🗂️ Insert Data into SQL", key="insert_sql_btn"):
    if 'df' not in st.session_state:
        st.warning("⚠️ Please fetch data first before inserting into SQL.")
    else:
        df = st.session_state['df']
        df = df.where(pd.notnull(df), None)

        st.write("🗂 Inserting data into SQL...")

       
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS artifact_metadata (
                id INT PRIMARY KEY,
                title TEXT,
                culture TEXT,
                period TEXT,
                century TEXT,
                department TEXT,
                classification TEXT,
                accessionyear INT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS artifact_media (
                objectid INT,
                mediacount INT,
                colorcount INT,
                `rank` FLOAT,
                datebegin INT,
                dateend INT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS artifact_colors (
                objectid INT,
                hue TEXT,
                percent FLOAT,
                css3 TEXT
            )
        """)

        for _, row in df.iterrows():
            try:
              
                cursor.execute("""
                    INSERT IGNORE INTO artifact_metadata 
                    (id, title, culture, period, century, department, classification, accessionyear)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    row.get("id"),
                    row.get("title"),
                    row.get("culture"),
                    row.get("period"),
                    row.get("century"),
                    row.get("department"),
                    row.get("classification"),
                    row.get("accessionyear")
                ))

               
                cursor.execute("""
                    INSERT IGNORE INTO artifact_media 
                    (objectid, mediacount, colorcount, `rank`, datebegin, dateend)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    row.get("id"),
                    row.get("mediacount"),
                    row.get("colorcount"),
                    row.get("rank"),
                    row.get("datebegin"),
                    row.get("dateend")
                ))

               
                colors = row.get("colors", [])
                if isinstance(colors, list):
                    for c in colors:
                        cursor.execute("""
                            INSERT IGNORE INTO artifact_colors 
                            (objectid, hue, percent, css3)
                            VALUES (%s, %s, %s, %s)
                        """, (
                            row.get("id"),
                            c.get("hue"),
                            c.get("percent"),
                            c.get("css3")
                        ))
            except Exception as e:
                st.warning(f"⚠️ Skipped: {e}")
                continue

        conn.commit()
        st.success("✅ Data successfully inserted into SQL tables!")


st.divider()
st.header("🔎 Run Pre-Written Queries")

queries = {
    "1. Artifacts from 11th century (Byzantine culture)": """
        SELECT * FROM artifact_metadata 
        WHERE century='11th century' AND culture='Byzantine';
    """,
    "2. Unique cultures represented": """
        SELECT DISTINCT culture FROM artifact_metadata WHERE culture IS NOT NULL;
    """,
    "3. Artifacts from the Archaic Period": """
        SELECT * FROM artifact_metadata WHERE period='Archaic Period';
    """,
    "4. Artifact Titles ordered by Accession Year (Descending)": """
        SELECT title, accessionyear FROM artifact_metadata
        WHERE accessionyear IS NOT NULL ORDER BY accessionyear DESC;
    """,
    "5. Number of Artifacts per Department": """
        SELECT department, COUNT(*) AS artifact_count
        FROM artifact_metadata WHERE department IS NOT NULL
        GROUP BY department ORDER BY artifact_count DESC;
    """,
    "6. Artifacts with more than 1 image": """
        SELECT * FROM artifact_media WHERE colorcount > 1;
    """,
    "7. Average Rank of All Artifacts": """
        SELECT AVG(`rank`) AS average_rank FROM artifact_media;
    """,
    "8. Artifacts with higher colorcount than mediacount": """
        SELECT * FROM artifact_media WHERE colorcount > mediacount;
    """,
    "9. Artifacts created between 1500 and 1600": """
        SELECT * FROM artifact_media WHERE datebegin >= 1500 AND dateend <= 1600;
    """,
    "10. Artifacts with no media files": """
        SELECT COUNT(*) AS artifacts_without_media FROM artifact_media WHERE mediacount = 0;
    """,
    "11. Distinct hues used": """
        SELECT DISTINCT hue FROM artifact_colors;
    """,
    "12. Top 5 most used hues": """
        SELECT hue, COUNT(*) AS usage_count
        FROM artifact_colors
        GROUP BY hue ORDER BY usage_count DESC LIMIT 5;
    """,
    "13. Average coverage percentage per hue": """
        SELECT hue, AVG(percent) AS avg_coverage
        FROM artifact_colors GROUP BY hue;
    """,
    "14. Colors used for each artifact ID": """
        SELECT objectid, hue, css3, percent FROM artifact_colors ORDER BY objectid;
    """,
    "15. Total color entries in dataset": """
        SELECT COUNT(*) AS total_color_entries FROM artifact_colors;
    """,
    "16. Artifact titles and hues for Byzantine culture": """
        SELECT m.title, c.hue
        FROM artifact_metadata AS m
        JOIN artifact_colors AS c ON m.id = c.objectid
        WHERE m.culture = 'Byzantine';
    """,
    "17. Each artifact title with its hues": """
        SELECT m.title, c.hue 
        FROM artifact_metadata m
        JOIN artifact_colors c ON m.id = c.objectid;
    """,
    "18. Titles, cultures, and media ranks (non-null period)": """
        SELECT m.title, m.culture, media.rank
        FROM artifact_metadata m
        JOIN artifact_media media ON m.id = media.objectid
        WHERE m.period IS NOT NULL;
    """,
    "19. Top 10 ranked artifacts including color hue 'Grey'": """
        SELECT m.title, media.rank
        FROM artifact_metadata m
        JOIN artifact_media media ON m.id = media.objectid
        JOIN artifact_colors c ON m.id = c.objectid
        WHERE c.hue = 'Grey'
        ORDER BY media.rank DESC
        LIMIT 10;
    """,
    "20. Artifacts per classification with average media count": """
        SELECT m.classification, COUNT(m.id) AS artifact_count, AVG(a.mediacount) AS avg_media_count
        FROM artifact_metadata AS m
        JOIN artifact_media AS a ON m.id = a.objectid
        WHERE m.classification IS NOT NULL
        GROUP BY m.classification
        ORDER BY artifact_count DESC;
    """,
    "21. Ancient Artifacts (before 1000 AD)": """
        SELECT id, title, culture, datebegin, dateend, department 
        FROM artifact_metadata 
        WHERE datebegin < 1000 
        ORDER BY datebegin ASC 
        LIMIT 20;
    """,
    "22. Department Contribution Percentage": """
        SELECT department, 
        ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM artifact_metadata), 2) AS percentage_share 
        FROM artifact_metadata 
        WHERE department IS NOT NULL 
        GROUP BY department 
        ORDER BY percentage_share DESC;
    """,
    "23. Department with Latest Artifacts (Avg dateend)": """
        SELECT department, AVG(dateend) AS avg_latest_year 
        FROM artifact_metadata 
        WHERE dateend IS NOT NULL 
        GROUP BY department 
        ORDER BY avg_latest_year DESC 
        LIMIT 10;
    """,
    "24. Departments with Most Cultural Diversity": """
        SELECT department, COUNT(DISTINCT culture) AS unique_cultures 
        FROM artifact_metadata 
        WHERE culture IS NOT NULL 
        GROUP BY department 
        ORDER BY unique_cultures DESC 
        LIMIT 10;
    """,
    "25. Compare Artifact Count by Material": """
        SELECT medium AS material, COUNT(*) AS total_artifacts 
        FROM artifact_metadata 
        WHERE medium IS NOT NULL 
        GROUP BY medium 
        ORDER BY total_artifacts DESC 
        LIMIT 15;
    """,
}

query_choice = st.selectbox("📊 Choose a query to run:", list(queries.keys()))

if st.button("▶️ Run Query", key="run_query_btn"):
    cursor.execute(queries[query_choice])
    rows = cursor.fetchall()
    cols = [desc[0] for desc in cursor.description]
    df_query = pd.DataFrame(rows, columns=cols)
    st.dataframe(df_query)

  
    if len(df_query.columns) >= 2:
        fig = px.bar(df_query, x=df_query.columns[0], y=df_query.columns[1], title=query_choice)
        st.plotly_chart(fig)

conn.close()
