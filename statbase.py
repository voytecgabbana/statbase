import streamlit as st
import pandas as pd
import plotly.express as px
from sklearn.cluster import KMeans

# 1. KONFIGURACJA STRONY 
st.set_page_config(page_title="StatBase Studio", layout="wide")

# 2. STYLE CSS (Tło i kolory)
st.markdown("""
    <style>
        /* TŁO GŁÓWNE APLIKACJI */
        .stApp {
            background-image: linear-gradient(to right bottom, #0f2027, #203a43, #2c5364);
            color: white;
        }

        /* TŁO PANELU BOCZNEGO */
        [data-testid="stSidebar"] {
            background-color: rgba(0, 0, 0, 0.2); 
            border-right: 1px solid rgba(255, 255, 255, 0.1);
        }

        /* NAGŁÓWKI NA BIAŁO */
        h1, h2, h3, h4, h5, h6 {
            color: #ffffff !important;
        }
        
        /* DROBNE TEKSTY NA JASNOSZARO */
        .stMarkdown, p, label {
            color: #e0e0e0 !important;
        }
        
        /* METRYKI (KPI) NA ZIELONO */
        [data-testid="stMetricValue"] {
            color: #00e676 !important;
        }
    </style>
""", unsafe_allow_html=True)

# 3. STYLIZACJA TYTUŁU
st.markdown("""
    <h1 style='
        text-align: center;
        font-size: 80px;
        font-weight: 900;
        font-family: "Arial Black", sans-serif;
        margin-bottom: 20px;
        background: linear-gradient(to right, #78909c, #eceff1, #b0bec5, #78909c);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: drop-shadow(0px 0px 5px rgba(255, 255, 255, 0.3));
    '>
        STATBASE
    </h1>
""", unsafe_allow_html=True)

st.markdown("<p style='text-align: center; color: #b0bec5; letter-spacing: 2px;'>TWOJE CENTRUM ANALIZY DANYCH</p>", unsafe_allow_html=True)


# 4. WGRYWANIE PLIKU
uploaded_file = st.file_uploader("Wgraj plik (CSV, XLSX, TXT)", type=["csv", "xlsx", "txt"])

if uploaded_file:
    # --- LOGIKA WCZYTYWANIA ---
    filename = uploaded_file.name
    try:
        if filename.endswith('.csv'):
            df = pd.read_csv(uploaded_file)
        elif filename.endswith('.xlsx'):
            df = pd.read_excel(uploaded_file)
        elif filename.endswith('.txt'):
            df = pd.read_csv(uploaded_file, sep=None, engine='python')
            
        # Naprawa dat
        for col in df.columns:
            if df[col].dtype == 'object':
                try:
                    df[col] = pd.to_datetime(df[col])
                except (ValueError, TypeError):
                    pass
                    
    except Exception as e:
        st.error(f"Błąd podczas wczytywania pliku: {e}")
        st.stop()

    # --- PANEL BOCZNY (FILTROWANIE) ---
    st.sidebar.header("🔍 Filtry Globalne")
    categorical_cols = df.select_dtypes(include=['object', 'string', 'category']).columns
    
    filtered_df = df.copy()

    if len(categorical_cols) > 0:
        filter_col = st.sidebar.selectbox("Wybierz kolumnę do filtrowania:", [None] + list(categorical_cols))
        
        if filter_col:
            unique_vals = df[filter_col].unique()
            selected_vals = st.sidebar.multiselect(
                f"Wybierz wartości z '{filter_col}':", 
                unique_vals, 
                default=unique_vals
            )
            
            if selected_vals:
                filtered_df = df[df[filter_col].isin(selected_vals)]
            else:
                st.warning("Musisz wybrać przynajmniej jedną wartość!")
                st.stop()

    # --- ZAKŁADKI ---
    tab1, tab2, tab3, tab4 = st.tabs([" Dane i Edycja", " Wykresy", " Korelacje", "ML/ Klastrowanie"])

    # ZAKŁADKA 1: DANE
    with tab1:
        st.header("Podgląd i edycja")
        # Sprawdzamy czy są jakieś braki
        missing_values = filtered_df.isnull().sum().sum()
        
        if missing_values > 0:
            st.warning(f" Uwaga! Twój plik zawiera {missing_values} brakujących wartości (pustych komórek).")
            
            col_clean1, col_clean2 = st.columns(2)
            if col_clean1.button(" Usuń wiersze z pustymi danymi"):
                filtered_df = filtered_df.dropna()
                st.success("Usunięto puste wiersze! Zmiana widoczna w tabeli poniżej.")
        else:
            st.success(" Dane są kompletne (brak pustych komórek).")
        
        

        edited_df = st.data_editor(filtered_df, num_rows="dynamic", key="editor")

        st.divider()
        st.subheader(" Podsumowanie liczbowe (KPI)")
        
        kpi1, kpi2, kpi3 = st.columns(3)
        numeric_cols_kpi = edited_df.select_dtypes(include=['float', 'int']).columns

        # SEKCJA EDYCJI KPI
        with st.expander(" Pokaż szczegółowe statystyki (Describe)"):
            st.write("Szybki podgląd statystyczny (średnia, odchylenie, min/max, kwartyle):")
            st.dataframe(edited_df.describe())

        if len(numeric_cols_kpi) > 0:
            selected_kpi_col = st.selectbox("Wybierz kolumnę do KPI:", numeric_cols_kpi)
            
            total_sum = edited_df[selected_kpi_col].sum()
            avg_value = edited_df[selected_kpi_col].mean()
            max_value = edited_df[selected_kpi_col].max()
            
            kpi1.metric(label=f"Suma: {selected_kpi_col}", value=f"{total_sum:,.2f}")
            kpi2.metric(label=f"Średnia: {selected_kpi_col}", value=f"{avg_value:,.2f}")
            kpi3.metric(label=f"Max: {selected_kpi_col}", value=f"{max_value:,.2f}")
        else:
            st.info("Brak kolumn liczbowych do wyświetlenia statystyk.")

        st.sidebar.divider()
        st.sidebar.subheader(" Eksport")
        csv_data = edited_df.to_csv(index=False).encode('utf-8')
        st.sidebar.download_button(
            label="Pobierz edytowane dane (CSV)",
            data=csv_data,
            file_name='przetworzone_dane.csv',
            mime='text/csv',
        )
        with st.expander("Narzędzie do czyszczenia danych (Data Cleaning)"):
            c_clean1, c_clean2, c_clean3 = st.columns(3)

        # Usuwanie duplikatów danych (podwojonych)
        if c_clean1.button("Usuń duplikaty"):
            before = len(edited_df)
            edited_df.drop_duplicates(implace = True)
            after = len(edited_df)
            st.success(f"Usunięto {before - after} zduplikowanych wierszy.")
        
        # Wypełnienie braków zerami
        if c_clean2.button("Wypełnij puste zerami"):
            num_cols = edited_df.select_dtypes(include=["number"]).columns
            edited_df[num_cols] = edited_df[num_cols].fillna(0)
            st.success("Puste komórki w kolumnach liczbowych zostały zamienione na 0.")

        # Zamienienie nazw kolumn na małe litery ("Data -> data")
        if c_clean3.button("Nazwy kolumn: małe litery"):
            edited_df.columns = [c.lower() for c in edited_df.columns]
            st.success("Zamieniono nazwy kolumn na małe litery.")
            st.rerun() # odświeżenie apki 
        

    # ZAKŁADKA 2: WYKRESY
    with tab2:
        st.header("Kreator Wykresów")
        c1, c2 = st.columns([1, 3])

        with c1:
            st.markdown("### Ustawienia")
            chart_type = st.selectbox(
                "Rodzaj wykresu",
                ["Słupkowy (Bar)", "Liniowy (Line)", "Punktowy (Scatter)", "Kołowy (Pie)", "Histogram"]
            )
            x_axis = st.selectbox("Wybierz Oś X", edited_df.columns)
            numeric_cols = edited_df.select_dtypes(include=['float', 'int']).columns.tolist()
            if numeric_cols:
                y_axis = st.selectbox("Wybierz Oś Y (Miara)", numeric_cols)
            else:
                y_axis = None
            
            color_col = st.selectbox("Kolorowanie (Opcjonalne)", [None] + list(edited_df.columns))
            st.markdown("---")
            aggregation_type = st.selectbox(
                "Agregacja",
                ["Brak (Surowe dane)", "Suma (Sum)", "Średnia (Mean)", "Mediana", "Minimum", "Maksimum"]
            )

        with c2:
            if y_axis:
                data_to_plot = edited_df.copy()
                title_prefix = "Analiza"

                if aggregation_type != "Brak (Surowe dane)":
                    agg_funcs = {
                        "Suma (Sum)": "sum", "Średnia (Mean)": "mean",
                        "Mediana": "median", "Minimum": "min", "Maksimum": "max"
                    }
                    selected_agg = agg_funcs[aggregation_type]
                    
                    if color_col:
                        data_to_plot = data_to_plot.groupby([x_axis, color_col])[y_axis].agg(selected_agg).reset_index()
                    else:
                        data_to_plot = data_to_plot.groupby(x_axis)[y_axis].agg(selected_agg).reset_index()
                    title_prefix = f"{aggregation_type}:"

                st.markdown(f"#### {title_prefix} {y_axis} wg {x_axis}")
                
                # Ustawienia wyglądu wykresu: przezroczyste tło + delikatne linie siatki
                chart_bg_config = dict(
                    plot_bgcolor='rgba(0,0,0,0)', 
                    paper_bgcolor='rgba(0,0,0,0)', 
                    font=dict(color='white'),
                    
                    # Ustawienia osi X (poziomej)
                    xaxis=dict(
                        showgrid=True,
                        gridcolor='rgba(255, 255, 255, 0.2)', # Biały z 20% widoczności
                        zerolinecolor='rgba(255, 255, 255, 0.5)' # Mocniejsza linia zerowa
                    ),
                    
                    # Ustawienia osi Y (pionowej)
                    yaxis=dict(
                        showgrid=True,
                        gridcolor='rgba(255, 255, 255, 0.2)',
                        zerolinecolor='rgba(255, 255, 255, 0.5)'
                    )
                )

                if chart_type == "Słupkowy (Bar)":
                    fig = px.bar(data_to_plot, x=x_axis, y=y_axis, color=color_col)
                    fig.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)', # Przezroczyste tło "papieru"
                        plot_bgcolor='rgba(0,0,0,0)',  # Przezroczyste tło wykresu
                        font=dict(color='white')       # Biała czcionka na wykresie
                        )
                elif chart_type == "Liniowy (Line)":
                    fig = px.line(data_to_plot, x=x_axis, y=y_axis, color=color_col)
                    fig.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)', # Przezroczyste tło "papieru"
                        plot_bgcolor='rgba(0,0,0,0)',  # Przezroczyste tło wykresu
                        font=dict(color='white'))       # Biała czcionka na wykresie
                elif chart_type == "Punktowy (Scatter)":
                    fig = px.scatter(data_to_plot, x=x_axis, y=y_axis, color=color_col)
                    fig.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)', # Przezroczyste tło "papieru"
                        plot_bgcolor='rgba(0,0,0,0)',  # Przezroczyste tło wykresu
                        font=dict(color='white'))       # Biała czcionka na wykresie
                elif chart_type == "Kołowy (Pie)":
                    fig = px.pie(data_to_plot, names=x_axis, values=y_axis)
                    fig.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)', # Przezroczyste tło "papieru"
                        plot_bgcolor='rgba(0,0,0,0)',  # Przezroczyste tło wykresu
                        font=dict(color='white')  )     # Biała czcionka na wykresie
                # ... istniejące if/elif ...
                elif chart_type == "Histogram":
                    # Histogram potrzebuje tylko jednej zmiennej głównej (X)
                    fig = px.histogram(data_to_plot, x=x_axis, color=color_col)
                    fig.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)', # Przezroczyste tło "papieru"
                        plot_bgcolor='rgba(0,0,0,0)',  # Przezroczyste tło wykresu
                        font=dict(color='white')  )     # Biała czcionka na wykresie

                fig.update_layout(chart_bg_config)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Wybierz kolumny liczbowe w ustawieniach.")

    # ZAKŁADKA 3: KORELACJE
    with tab3:
        st.header("Analiza zależności (Heatmap)")
        numeric_df = edited_df.select_dtypes(include=['float', 'int'])
        
        if len(numeric_df.columns) > 1:
            corr_matrix = numeric_df.corr()
            fig_corr = px.imshow(
                corr_matrix, 
                text_auto=True, 
                aspect="auto", 
                color_continuous_scale='RdBu_r',
                title="Macierz Korelacji"
            )
            # Przezroczyste tło dla heatmapy
            fig_corr.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
            st.plotly_chart(fig_corr, use_container_width=True)
        else:
            st.warning("Potrzebujesz co najmniej dwóch kolumn liczbowych do analizy korelacji.")
    # ZAKŁADKA 4: KLASTROWANIE I UCZENIE MASZYNOWE
    with tab4:
        st.header("Algorytm K-Średnich (Klastrowanie)")
        st.write("Moduł ten został stworzony przy wykorzystaniu Nauczania Maszynowego by automatycznie wykryć klastry (grupy) w twoich danych")

        # Wybranie kolumn do klastrowania (jedynie wybieram kolumny liczbowe int() i float())
        numeric_cols_ml = edited_df.select_dtypes(include=['float', 'int']).columns

        if len(numeric_cols_ml) >= 2:
            st.info("Proszę wybrać 2 cechy, na podstawie których AI ma podzienić dane na grupy")

            col_ml1, col_ml2 = st.columns(2)
            feat_1 = col_ml1.selectbox("Cecha 1 (oś X)", numeric_cols_ml, index = 0)
            feat_2 = col_ml2.selectbox("Cecha 2", numeric_cols_ml, index = 1)


            # Wybranie liczby grup (wybranie liczby K)
            n_clusters = st.slider("Na ile grup chcesz podzielić dane?", min_value = 2, max_value= 10, value= 3 )

            if st.button("Uruchom Klastrowanie (Algorytm K-Średnich"):

                # Przygotowanie danych do klastrowania
                X = edited_df[[feat_1, feat_2]].dropna()

                # Uruchamiamy model K-Średnich
                kmeans = KMeans(n_clusters=n_clusters, random_state= 42, n_init= 10)
                clusters = kmeans.fit_predict(X)

                # Dodajemy wyniki do DF (dataframe) przy czym tworzymy kopie zapasową aby nie zepsuć oryginału 
                df_clustered = X.copy()
                df_clustered["Klaster"] = clusters.astype(str) #zamieniamy na tekst aby kolory były dyskretne


                # Wizualizujemy wyniki
                fig_ml = px.scatter( df_clustered, x=feat_1, y=feat_2, color="Klaster", title= f"Wynik grupowania: {n_clusters} klastrów", symbol="Klaster",
                                    color_discrete_sequence=px.colors.qualitative.Bold) 
                
                # Stylowanie zgodnie z motywem przewodnim
                fig_ml.update_layout(
                    plot_bgcolor = "rgba(0,0,0,0)",
                    paper_bgcolor = "rgba(0,0,0,0)",
                    font = dict(color="white"),
                    xaxis = dict(showgrid= True, gridcolor = "rgba(255, 255, 255, 0.2)" ),
                    yaxis= dict(showgrid=True, gridcolor='rgba(255, 255, 255, 0.2)')
                )

                st.plotly_chart(fig_ml, use_container_width= True)
                st.success("Klastrowanie zakończone pomyślnie! Każdy kolor odpowiada innej grupie znalezionej przez algorytm")
                
        else:
            st.warning("Potrzebujesz co najmniej dwóch kolumn liczbowych do grupowania.")
                         
else:
    st.info(" Witaj w StatBase Studio! Wgraj plik CSV, XLSX lub TXT, aby rozpocząć.")

