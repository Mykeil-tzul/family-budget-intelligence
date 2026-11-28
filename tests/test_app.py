"""Streamlit user flows with fictional figures."""
from pathlib import Path
import unittest
from streamlit.testing.v1 import AppTest
APP=Path(__file__).resolve().parents[1]/'app.py'
def button(app,label):return next(w for w in app.button if w.label==label)
def field(app,kind,label):return next(w for w in getattr(app,kind) if w.label==label)
class AppFlows(unittest.TestCase):
 def start(self):
  app=AppTest.from_file(str(APP)).run(timeout=20);self.assertFalse(app.exception);return app
 def test_confirm_once(self):
  app=self.start();before=len(app.session_state['transactions'])
  button(app,'🧾 Draft an expense').click().run()
  self.assertEqual(len(app.session_state['transactions']),before)
  self.assertEqual(app.session_state['draft']['amount'],1800)
  button(app,'Confirm transaction').click().run()
  self.assertEqual(len(app.session_state['transactions']),before+1)
  self.assertEqual(app.session_state['transactions'][-1]['category'],'Dining')
  app.run();self.assertEqual(len(app.session_state['transactions']),before+1);self.assertFalse(app.exception)
 def test_blank_refund_and_periods(self):
  app=self.start();button(app,'Start my own plan').click().run()
  self.assertEqual(app.session_state['transactions'],[])
  field(app,'text_input','Description').set_value('Fictional grocery refund')
  field(app,'number_input','Amount in dollars').set_value(-12.35)
  button(app,'Add transaction').click().run()
  self.assertEqual(app.session_state['transactions'][-1]['amount'],-1235)
  for period in ('Daily','Weekly','Monthly'):
   field(app,'radio','Breakdown period').set_value(period).run();self.assertFalse(app.exception)
  button(app,'Clear transaction ledger').click().run();self.assertEqual(app.session_state['transactions'],[])
 def test_workspace_roundtrip_into_fresh_session(self):
  from workspace import AMOUNTS,COUNTS,encode_workspace,decode_workspace
  app=self.start();state=app.session_state
  settings={key:state[key] for key in (*AMOUNTS,*COUNTS,'calendar_horizon')}
  settings.update(budget_date=state['budget_date'].isoformat(),calendar_start=state['calendar_start'].isoformat())
  restored,ledger,events=decode_workspace(encode_workspace(settings,state['transactions'],state['events']))
  self.assertEqual(ledger,state['transactions']);self.assertEqual(events,state['events'])
  for key in (*AMOUNTS,*COUNTS):self.assertEqual(restored[key],state[key])
  fresh=self.start()
  for key,value in restored.items():fresh.session_state[key]=value
  fresh.session_state['transactions']=ledger;fresh.session_state['events']=events
  fresh.run();self.assertFalse(fresh.exception);self.assertEqual(fresh.session_state['transactions'],ledger)
