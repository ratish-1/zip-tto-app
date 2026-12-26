from streamlit.testing.v1 import AppTest
a=AppTest.from_file('app.py',default_timeout=30).run()
assert not a.exception
print([m.value for m in a.metric])
assert a.metric[0].value=='29,343' and a.metric[4].value=='85.72%'
a.multiselect[0].select('Hyderabad').run()
assert a.metric[3].value=='₹-52.14'
a.multiselect[1].select('control').run()
a.multiselect[3].select(1).run()
a.radio[0].set_value('store_id').run()
a.chat_input[0].set_value('Which city?').run()
assert not a.exception
