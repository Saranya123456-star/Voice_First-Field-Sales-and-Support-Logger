import streamlit as st

from services.client_matching import load_clients

with open("assets/styles.css", encoding="utf-8") as css:
    st.markdown(f"<style>{css.read()}</style>", unsafe_allow_html=True)

st.title("Customer Directory")
st.markdown(
    '<p class="page-subtitle">Browse the master customer list used for visit matching.</p>',
    unsafe_allow_html=True,
)

clients = load_clients()
search_col, city_col = st.columns([2, 1])
search = search_col.text_input("Search customers", placeholder="Company, contact, city, or client ID")
cities = ["All cities"] + sorted(clients["city"].dropna().astype(str).unique())
city_filter = city_col.selectbox("City", cities)

if search:
    mask = clients.astype(str).apply(
        lambda column: column.str.contains(search, case=False, na=False)
    ).any(axis=1)
    clients = clients[mask]
if city_filter != "All cities":
    clients = clients[clients["city"] == city_filter]

metric_cols = st.columns(3)
metric_cols[0].metric("Customers shown", len(clients))
metric_cols[1].metric("Cities in master list", clients["city"].nunique())
metric_cols[2].metric("Active customers", int((clients["status"] == "Active").sum()))

columns = [
    "client_id", "company", "contact_person", "called_as", "city",
    "area", "preferred_language", "products_of_interest", "status",
]
display = clients[columns].rename(columns={
    "client_id": "Client ID",
    "company": "Company",
    "contact_person": "Contact",
    "called_as": "Known as",
    "city": "City",
    "area": "Area",
    "preferred_language": "Language",
    "products_of_interest": "Products of interest",
    "status": "Status",
})
if display.empty:
    st.info("No customers match your search.")
else:
    st.dataframe(display, width="stretch", hide_index=True)
