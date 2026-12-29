"""Source-model tests of legacy capture parser; newer collector's test model is reused.
No native Tera Term, Windows or target network is opened.
Usage: python3 test_capture_safety.py capture.ttl --collector-tests ../collector/tests
"""
from pathlib import Path
import argparse,sys
p=argparse.ArgumentParser()
p.add_argument('macro',type=Path)
p.add_argument('--collector-tests',type=Path,required=True)
a=p.parse_args()
sys.path.insert(0,str(a.collector_tests.resolve()))
from test_collector_procedures import Model
from check_ttl import Checker,known_words
passed=[]
def parse(data,kind,expected):
    m=Model(a.macro)
    m.v.update(input_path=b'input',input_kind=kind,longest_host=0,longest_command=0)
    m.files[b'input']=data
    m.run('read_input')
    assert m.v['parse_ok']==expected,(data,m.v.get('parse_ok'))
    return m
for name,data,kind,ok in [
    ('host_comments',b'\xef\xbb\xbf#example\r\nSW01\r\n192.0.2.10',0,1),
    ('host_case_duplicates',b'SW01\nsw01',0,0),
    ('host_path_separator',b'../bad',0,0),
    ('host_space_and_switch',b'SW01 /option',0,0),
    ('host_windows_reserved',b'CON.example',0,0),
    ('host_trailing_dot',b'SW01.',0,0),
    ('host_long',b'x'*81,0,0),
    ('cmd_show_valid',b'show version\n;comment\nshow ip route | include 10.0.0.0',1,1),
    ('cmd_config_rejected',b'show version\nconfigure terminal',1,0),
    ('cmd_redirect_rejected',b'show version | red tftp://192.0.2.2/example',1,0),
    ('cmd_append_rejected',b'show version | app example',1,0),
    ('cmd_tee_rejected',b'show version | t example',1,0),
    ('cmd_help_rejected',b'show version ?',1,0),
    ('cmd_control_rejected',b'show x\x1b',1,0),
    ('cmd_long_rejected',b'show '+b'x'*236,1,0),
    ('cmd_snapshot',b'show clock\nshow version',1,1)
]:
    m=parse(data,kind,ok)
    if name=='cmd_snapshot':
        assert m.v['commands'][:2]==[b'show clock',b'show version']
        m.files[b'input']=b'not a show'
        assert m.v['commands'][:2]==[b'show clock',b'show version']
    passed.append(name)
s=a.macro.read_text(encoding='utf-8-sig')
assert s.count('fileopen input_fd input_path')==1
assert 'fileopen commands_fh' not in s and 'fileopen hosts_fh' not in s
assert s.index('call read_input')<s.index('getenv ')<s.index('connect bootstrap')
assert s.count("setenv 'TT_")==8
assert "title telnet_choices" not in s
assert "'Capture mode' telnet_choices 0" in s
assert 'if telnet_allowed = 0 then' in s
for label in ('try_ssh','try_telnet'):
    start=s.index(':'+label+'\n')
    end=s.index('connect conn_cmd',start)
    assert 'testlink\nif result <> 1 then' in s[start:end]
passed.extend(['frozen_inputs_before_credentials','telnet_off_default_wiring','credential_env_clear_wiring','link_guard_wiring'])
# static check of full macro.
c=Checker(known_words()); c.check(a.macro)
# The CLI checker is executed separately for exact issue list and exit.
print('PASS',len(passed),', '.join(passed))
