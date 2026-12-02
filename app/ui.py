import time
from uuid import uuid4

import psycopg
import streamlit as st
from kafka.errors import KafkaError

from app.events import TOPIC, new_request, producer
from app.storage import connect

APP_NAME = "NextItem"

st.set_page_config(page_title=APP_NAME, layout="wide")
st.markdown("""
<style>
.block-container {max-width: 1050px; padding-top: 3rem;}
h1, h2, h3 {letter-spacing: -.025em;}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def broker():
    return producer()


@st.cache_data(ttl=300)
def catalog():
    with connect() as db:
        return {key: (category, colour) for key, category, colour in db.execute(
            "SELECT product_id, category, colour FROM products ORDER BY category, product_id"
        )}


def history(visitor):
    with connect() as db:
        return db.execute(
            """SELECT created_at, product_id, strategy, item_ids FROM recommendations
               WHERE visitor_id = %s ORDER BY seq DESC LIMIT 20""", (visitor,),
        ).fetchall()


def send(item=None):
    st.session_state.pending = new_request(st.session_state.visitor.strip(), item)
    st.session_state.sent = False


def change_visitor():
    st.session_state.pop("pending", None)


def new_visitor():
    st.session_state.visitor = f"guest-{uuid4().hex[:8]}"
    change_visitor()


def wait_for_result(event):
    if not st.session_state.sent:
        broker().send(TOPIC, key=event["visitor_id"], value=event).get(timeout=12)
        st.session_state.sent = True
    deadline = time.monotonic() + 5
    with connect() as db:
        while time.monotonic() < deadline:
            if db.execute("SELECT 1 FROM recommendations WHERE request_id = %s",
                          (event["request_id"],)).fetchone():
                return True
            time.sleep(0.2)
    return False


if "visitor" not in st.session_state:
    new_visitor()
st.title(APP_NAME)
st.write("Рекомендательная система для маркетплейса одежды")

visitor_col, new_col = st.columns([3, 1], vertical_alignment="bottom")
visitor = visitor_col.text_input("Посетитель", key="visitor", max_chars=100,
                                on_change=change_visitor).strip()
new_col.button("Новый посетитель", on_click=new_visitor, use_container_width=True)
if not visitor:
    st.info("Введите имя посетителя или создайте нового.")
    st.stop()

try:
    products = catalog()
    pending = st.session_state.get("pending")
    if pending:
        with st.spinner("Сервис подбирает товары…"):
            ready = wait_for_result(pending)
        if ready:
            del st.session_state.pending
        else:
            st.info("Запрос в очереди. Проверьте результат через несколько секунд.")
            st.button("Проверить результат")
            st.stop()
    rows = history(visitor)
except (KafkaError, psycopg.Error, OSError):
    st.error("Не удалось связаться с сервисом. Повторите запрос, когда соединение восстановится.")
    st.button("Повторить запрос")
    st.stop()


def label(item):
    category, colour = products[item]
    return f"{category} · {colour} · {item}"


browse, recommendations = st.columns([2, 3], gap="large")
with browse:
    st.subheader("Каталог")
    categories = sorted({category for category, _ in products.values()})
    category = st.selectbox("Категория", categories)
    selected = st.selectbox("Карточка товара", [k for k, v in products.items() if v[0] == category],
                            format_func=label)
    st.button("Открыть товар", on_click=send, args=(selected,), type="primary")
    st.divider()
    if rows:
        viewed = next((r[1] for r in rows if r[1]), None)
        if viewed:
            st.caption("Последний просмотр среди 20 последних запросов")
            st.write(label(viewed))
    st.button("Получить подборку", on_click=send)

with recommendations:
    st.subheader("Что посмотреть дальше")
    if rows:
        _, _, strategy, items = rows[0]
        if strategy == "item_knn":
            st.caption("По вашим последним просмотрам")
        else:
            st.caption("Популярные товары за сутки · при равенстве учитываем просмотры в обучающей выборке")
        for i, item in enumerate(items, start=1):
            st.button(f"{i:02}　 {label(item)}", key=f"rec-{item}", on_click=send,
                      args=(item,), use_container_width=True)
        if not items:
            st.info("Вы просмотрели весь каталог.")
    else:
        st.info("Нажмите «Получить подборку», чтобы увидеть популярное, или откройте товар в каталоге.")

if rows:
    st.divider()
    st.subheader("История подборок")
    st.dataframe([{
        "Время (UTC)": created.strftime("%d.%m %H:%M:%S"),
        "Открытый товар": label(item) if item else "Запрос подборки",
        "Источник": "По просмотрам" if strategy == "item_knn" else "Популярное",
        "Рекомендации": ", ".join(items),
    } for created, item, strategy, items in rows], hide_index=True, use_container_width=True)
