"""Local tests for the importer. Mock rows are test-only, never written to game data."""
import collections as C, json, random, unittest
from pathlib import Path
from unittest.mock import patch
import expand_bank as e

class Reader:
    def __init__(self,data):self.data=data
    def rows(self,provider,name):yield from self.data.get((provider,name),[])

class BankTests(unittest.TestCase):
    def test_current_database(self):
        root=Path(__file__).parent
        b=json.loads((root/'questions.json').read_text(encoding='utf8'));l=json.loads((root/'lists.json').read_text(encoding='utf8'))
        self.assertTrue(e.check(b,l,full=len(b['quiz'])==10000))
    def test_path_no_guessed_clubs(self):
        self.assertEqual(e.connected_path([('2010-01-01','A','B'),('2012-01-01','B','C'),('2014-01-01','X','Y')]),[(None,'A'),('2010-01-01','B'),('2012-01-01','C')])
        self.assertEqual(e.connected_path([('2010-01-01','A','B'),('2010-01-01','B','C')]),[])
    def test_transfer_import(self):
        players=[dict(player_id='1',name='Test Player',first_name='Test',last_name='Player',highest_market_value_in_eur='30000000',international_caps='40',country_of_birth='Brazil',position='Attack',date_of_birth='1990-01-01')]
        clubs=[dict(club_id=str(i),name='Club '+chr(64+i),domestic_competition_id='GB1',stadium_name='Arena '+str(i)) for i in (1,2,3,4)]
        tr=[dict(player_id='1',transfer_date=f'201{i}-07-01',from_club_id=str(i),to_club_id=str(i+1),from_club_name='Club '+chr(64+i),to_club_name='Club '+chr(65+i)) for i in (1,2,3)]
        g=[dict(game_id='99',competition_id='GB1',date='2014-08-01',home_club_id='3',away_club_id='4',home_club_goals='2',away_club_goals='0')]
        a=[dict(game_id='99',player_id='1',player_club_id='3',goals='2')]
        r=Reader({('tm','players'):players,('tm','clubs'):clubs,('tm','transfers'):tr,('tm','games'):g,('tm','appearances'):a})
        with patch.object(e,'CAREER_TARGET',{d:int(i==0) for i,d in enumerate(e.LEVELS)}):
            ca,m,t,b,g=e.import_tm(r,random.Random(11),{'quiz':[],'career':[]})
        self.assertEqual(len(ca),1);self.assertEqual(ca[0]['clues'],['Club A','2011 • Club B','2012 • Club C','2013 • Club D']);self.assertEqual(len(m),3);self.assertTrue(any(q['kind']=='artilheiro_partida' for q in g));self.assertTrue(any(q['kind']=='nascimento' and q['display']=='Brasil' for q in b))
    def test_wc_lineups_and_connections(self):
        people=[dict(player_id=f'p{i}',family_name=f'Player{i}',given_name='Test',female='0',count_tournaments='2') for i in range(31)]
        matches=[];apps=[];squads=[]
        for j,y in enumerate((2014,2018,2022)):
            m=f'm{j}';name=f'{y} FIFA Men\'s World Cup';matches.append(dict(tournament_name=name,match_id=m,home_team_id='a',away_team_id='b',home_team_name='Brazil',away_team_name='France',home_team_score='1',away_team_score='0',match_date=f'{y}-06-12',stage_name='group stage',stadium_name='Test Arena'))
            for i in [0]+list(range(j*10+1,j*10+11)):
                apps.append(dict(match_id=m,team_id='a',player_id=f'p{i}',starter='1'))
            for i in range(22):squads.append(dict(tournament_name=name,team_id='a',team_name='Brazil',player_id=f'p{i}',shirt_number=str(i+1)))
        r=Reader({('wc','players'):people,('wc','matches'):matches,('wc','squads'):squads,('wc','player_appearances'):apps})
        q,l,xi,conn=e.import_wc(r,random.Random(13));self.assertEqual(len(l),3);self.assertEqual(len(xi),3);self.assertEqual(len(conn),1);self.assertEqual(conn[0]['display'],'Test Player0');self.assertEqual(len(l[0]['answers']),22)
    def test_select_exact_full_quota_with_mock_candidates(self):
        # Exercise the complete quota logic with a deterministic test fixture, not factual football content.
        root=Path(__file__).parent;base=json.loads((root/'questions.json').read_text(encoding='utf8'))
        if len(base['quiz'])==10000:self.skipTest('already expanded')
        def q(kind,cat,i):
            return dict(category=cat,question=f'Test only {kind} {cat} {i}',answers=['Test'],display='Test',source='test',source_record=str(i),explanation='test',kind=kind,reference_date='test',_ease=i%100,_pid=f'{kind}{i}',_event=(kind,i),_match=f'{kind}{i}')
        ca=[dict(answers=[f'Mock {i}'],clues=['A','B','C'],_ease=i%100) for i in range(1000-len(base['career']))]
        m=[q('transferencia_misteriosa','transferencias',i) for i in range(510)]
        xi=[q('escalacao_historica','desafios',i) for i in range(310)]
        co=[q('conexao_jogadores','desafios',i) for i in range(510)]
        pools=[q('mock_'+str(j),cat,i) for j,cat in enumerate(base['categories']) for i in range(1000)]
        out,cc,_=e.choose_additions(base,(ca,m,[],pools,[]),([],[],xi,co),random.Random(4));self.assertEqual(len(out)+len(base['quiz']),10000);self.assertEqual(len(cc)+len(base['career']),1000);self.assertEqual(C.Counter(x['difficulty'] for x in base['quiz']+out),e.QUIZ_TARGET);self.assertEqual(C.Counter(x['difficulty'] for x in base['career']+cc),e.CAREER_TARGET)
        self.assertEqual(sum(x['kind']=='transferencia_misteriosa' for x in out),500)
if __name__=='__main__':unittest.main()
