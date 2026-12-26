from streamlit.testing.v1 import AppTest
from insights import scenario, forecast, support, make_pdf

a = AppTest.from_file("app.py", default_timeout=35).run()
assert not a.exception
assert a.metric[0].value == "29,343" and a.metric[4].value == "85.72%"
a.multiselect[0].select("Hyderabad").run()
assert a.metric[3].value == "₹-52.14"
a.multiselect[0].unselect("Hyderabad").run()
for page in a.sidebar.radio[0].options:
    a.sidebar.radio[0].set_value(page).run()
    print(page, flush=True)
    assert not a.exception
    if page == "Customers":
        assert a.metric[1].value == "7,687"
    if page == "Simulator":
        assert a.metric[0].value == "₹-631,513"
        a.slider[0].set_value(40.0).run()
        assert "-" not in a.metric[0].value
    if page == "Ask Zippto":
        a.chat_input[0].set_value("Why Hyderabad?").run()
        assert "-52.14" in a.text[-1].value
        a.main.radio[0].set_value("Customer support").run()
        a.chat_input[0].set_value("Refund help").run()
        assert "merchant" in a.text[-1].value
assert scenario(10, 1, 0, 100, 0, 80, 2000, 0, 0)[2] is None
assert make_pdf("All", {}, __import__("pandas").DataFrame()).startswith(b"%PDF")

import pandas as pd
from insights import local
data=pd.read_parquet('results/cells.parquet')
night=data[data.band=='Night']
def ask(q):
    return local(q,night,night,{},data)
assert '₹-11.52' in ask('increase fee by ₹10')
assert '₹-8.10' in ask('set fee to ₹25')
assert '5,061' in ask('how many orders in Hyderabad')
assert 'Mumbai' in ask('compare Bombay and Bangalore') and 'Bengaluru' in ask('compare Bombay and Bangalore')
assert 'DuckDB' in ask('is SQL used')
assert 'Hyderabad' in ask('Hyderabad refunds') and 'Mumbai' not in ask('Hyderabad refunds')
assert 'merchant' in support('where is my refund?')
assert 'weeks 1 to 8' in ask('week 10 orders')
a.sidebar.radio[0].set_value('Overview').run()
a.multiselect[0].select('Hyderabad').run()
a.sidebar.button[0].click().run()
assert a.metric[0].value=='29,343'
