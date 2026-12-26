"""Logic tests using stand-in game modules. These do NOT run the real game."""
import os, sys, types, tempfile, unittest
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,'..','src'))
def mod(n,**k):
    m=types.ModuleType(n); m.__dict__.update(k); sys.modules[n]=m; return m
class V:
    def __init__(s,x,z): s.x,s.y,s.z=x,0,z
    def __sub__(s,o): return V(s.x-o.x,s.z-o.z)
    def magnitude(s): return (s.x**2+s.z**2)**.5
class Gen:
    def __init__(s): s.p=[];s.c=[];s.s=[];s.g=[]
    def get_parent_sim_ids_gen(s): return iter(s.p)
    def get_children_sim_ids_gen(s): return iter(s.c)
    def get_siblings_sim_ids_gen(s): return iter(s.s)
    def get_grandparent_sim_ids_gen(s): return iter(s.g)
    def get_family_sim_ids_gen(s): return iter(s.p+s.c+s.s+s.g)
INFOS={}; SIMS=[]; ALARMS=[]; NOW=[1000]; GUID=[77]
class Info:
    is_selectable=is_dead=False; gender='m'
    def __init__(s,i,adult=True):
        s.sim_id=i;s.first_name='S%d'%i;s.last_name='X';s.is_human=True;s.is_young_adult_or_older=adult
        s.genealogy=Gen();s.so=[];s.spouse_sim_id=None;s.household_id=i;INFOS[i]=s
    def get_significant_other_sim_info(s,return_all=False): return s.so
    def incest_prevention_test(s,o): return True
class Sim:
    is_sim=True
    def __init__(s,i,x=0,z=0,adult=True,room=1):
        s.sim_info=Info(i,adult);s.sim_id=i;s.position=V(x,z);s.forward=V(0,1);s.level=0;s.zone_id=1;s.room=room;s.sleeping=False;s.sees=True;SIMS.append(s)
    def can_see(s,o): return s.sees
    is_dying=False; on_lot=True
    def is_on_active_lot(s): return s.on_lot
    def push_super_affordance(s,aff,target,ctx): s.pushed=aff; s.ended=[]; return types.SimpleNamespace(interaction=types.SimpleNamespace(social_group=types.SimpleNamespace(get_sis_registered_for_sim=lambda x:[types.SimpleNamespace(is_finishing=False,affordance=aff)]),is_finishing=False,running=True,affordance=aff,cancel=lambda *a,**k:s.ended.append(a)))
class T: Interaction_Woohoo=1; Interaction_TryForBaby=2
class Out: FAILURE='f'; SUCCESS='s'
class PT: TargetSim=1; SocialGroup=2; AllSims=3
mgr=types.SimpleNamespace(get=INFOS.get,instanced_sims_gen=lambda:iter(SIMS))
def room(z,pos,l): return next(s.room for s in SIMS if s.position is pos)
SCORES=[]; HAVE={}; BITS=[]; MET=type('has_met',(),{}); CHAT=type('sim_Chat',(),{}); TYPES={1:CHAT}
mod('services',get_instance_manager=lambda t:types.SimpleNamespace(types=TYPES if t==1 else {1:MET}),sim_info_manager=lambda:mgr,current_zone_id=lambda:5,
 family_tree_service=lambda:types.SimpleNamespace(is_relationship_incest=lambda a,b:False),
 relationship_service=lambda:types.SimpleNamespace(has_bit=lambda a,b,c:c in BITS,add_relationship_bit=lambda a,b,c:BITS.append(c),get_relationship_score=lambda a,b,t=None:HAVE.get(t,0),add_relationship_score=lambda a,b,n,t=None:SCORES.append((a,b,n)+((t,) if t else ()))),
 time_service=lambda:types.SimpleNamespace(sim_now=types.SimpleNamespace(absolute_minutes=lambda:NOW[0])),
 get_persistence_service=lambda:types.SimpleNamespace(get_save_slot_proto_guid=lambda:GUID[0]),
 get_event_manager=lambda:types.SimpleNamespace(register_single_event=lambda *a:None))
mod('alarms',add_alarm=lambda o,t,cb,repeating:ALARMS.append(cb) or cb,cancel_alarm=lambda h:ALARMS.remove(h))
mod('build_buy',get_room_id=room); mod('tag',Tag=T); mod('date_and_time',create_time_span=lambda minutes:minutes)
mod('event_testing'); mod('event_testing.test_events',TestEvent=types.SimpleNamespace(InteractionStart=1))
mod('interactions',ParticipantType=PT); mod('interactions.utils'); mod('interactions.utils.outcome_enums',OutcomeResult=Out)
mod('sims4').__path__=[]; mod('sims4.resources',Types=types.SimpleNamespace(INTERACTION=1,RELATIONSHIP_BIT=2)); sys.modules['sims4'].resources=sys.modules['sims4.resources']
mod('interactions.interaction_finisher',FinishingType=types.SimpleNamespace(NATURAL='n'))
class AOP:
    refuse=(); played=[]; forced=[]; by=[]; outcome=None
    def __init__(s,aff,target,sa,si): s.aff=aff
    def test(s,ctx): return s.aff.__name__ not in AOP.refuse
    def interaction_factory(s,ctx): s.actor=ctx.sim; return types.SimpleNamespace(interaction=types.SimpleNamespace(is_finishing=False,name=s.aff.__name__,outcome=AOP.outcome))
    def execute_interaction(s,i):
        AOP.played.append(i.name); AOP.by.append(s.actor.sim_id); AOP.last=i
        if hasattr(i,'test'): AOP.forced.append(i.name); assert i.test(skip_safe_tests=True)
        return True
mod('event_testing.results',TestResult=bool)
class Single:
    def __init__(s,actions): s._actions=actions
def act(result,anim='a'): return types.SimpleNamespace(outcome_result=result,animation_ref=anim)
def tested(*groups): return types.SimpleNamespace(_tested_outcomes=[types.SimpleNamespace(potential_outcomes=[types.SimpleNamespace(outcome=o) for o in g]) for g in groups],_fallback_outcomes=[types.SimpleNamespace(outcome=act('s','fallback'))])
AOP.outcome=tested([act('f')],[act('s','good')])
mod('interactions.utils.outcome',InteractionOutcomeSingle=Single)
mod('interactions.aop',AffordanceObjectPair=AOP)
class Super: is_finishing=False
mod('interactions.base').__path__=[]; mod('interactions.base.super_interaction',SuperInteraction=Super)
MOVE='TURBODRIVER:WickedWhims_AutoStart_AskForSex_Adaptive'
mod('interactions.priority',Priority=types.SimpleNamespace(High=2,Critical=3)); mod('interactions.context',InteractionContext=type('IC',(),{'SOURCE_SCRIPT':1,'__init__':lambda s,sim,*a:setattr(s,'sim',sim)})); mod('sims4.localization',LocalizationHelperTuning=types.SimpleNamespace(get_raw_text=str))
class Dlg:
    shown=[]
    def __init__(s,owner,text,title): s.owner,s.text,s.title=owner,text(),title(); s.response=None
    @staticmethod
    def TunableFactory(): return types.SimpleNamespace(default=Dlg)
    def set_responses(s,r): s.buttons=list(r)
    def show_dialog(s,on_response): s.cb=on_response; Dlg.shown.append(s)
    def click(s,n): s.response=-1 if n is None else s.buttons[n].dialog_response_id; s.cb(s)
class Resp:
    UiDialogUiRequest=types.SimpleNamespace(NO_REQUEST=0)
    def __init__(s,sort_order,dialog_response_id,text,ui_request): s.dialog_response_id=dialog_response_id; s.text=text()
mod('relationships'); mod('relationships.relationship_track',RelationshipTrack=types.SimpleNamespace(ROMANCE_TRACK='romance'))
mod('ui'); mod('ui.ui_dialog',UiDialog=Dlg,UiDialogResponse=Resp); mod('ui.ui_dialog_notification',UiDialogNotification=None)
class Zone:
    def on_loading_screen_animation_finished(self): return 'ok'
mod('zone',Zone=Zone)
from witness_drama import drama_config, drama_log, witness_memory as mem, witness_detection as det, delayed_confrontation as dc, branching_dialogue as bd, gossip_system as gs, positive_reactions as pr, slow_romance as sr, drama_settings as ds, animations as an
TYPES.update({n:type(n,(Super,) if n==MOVE else (),{}) for d in (drama_config.ROMANCE_ACTIONS,drama_config.SCENE_ACTIONS) for v in d.values() for n in v}); drama_config.SHOW_TEST_NOTIFICATIONS=False; drama_config.SUPPORTIVE_CHANCE=drama_config.ATTRACTED_CHANCE=0
FOLDER=tempfile.mkdtemp(); mem.mod_folder=ds.mod_folder=lambda:FOLDER
ERR=[]; det.log_error=lambda w:ERR.append((w,sys.exc_info()))
N=[0]
def run(name,a,b,tags=(),outcome='s',ticks=0,mid=None):
    N[0]+=1
    i=types.SimpleNamespace(sim=a,is_finishing=False,global_outcome_result=outcome,
      get_participants=lambda k:[a,b] if b else [a])
    i.affordance=type(name,(),{'get_category_tags':classmethod(lambda c:tags)})
    det.detector.handle_event(a.sim_info,1,types.SimpleNamespace(interaction=i))
    if mid: mid()
    for _ in range(ticks):
        for cb in list(ALARMS): cb(None)
    i.is_finishing=True
    for cb in list(ALARMS): cb(None)
KISS='mixer_social_PassionateKiss_targeted_romance_emotionSpecific'
class Tests(unittest.TestCase):
    def setUp(s):
        del SIMS[:],ALARMS[:],ERR[:]; INFOS.clear(); GUID[0]+=1; NOW[0]=1000; mem.load(); det.detector.watches.clear(); del det.recent_checks[:]
        s.a=Sim(1,0,5); s.b=Sim(2,1,5); s.w=Sim(3,0,0); s.sp=Info(4); s.a.sim_info.so=[s.sp]
    def tearDown(s): s.assertEqual(ERR,[]); s.assertEqual(ALARMS,[])
    def n(s): return len(mem.all_events())
    def test_parent_sees_kiss(s):
        s.w.sim_info.genealogy.c=[1]; run(KISS,s.a,s.b); e,=mem.all_events()
        s.assertEqual((e['witness'],e['incident'],e['betrayed']),(3,'kiss',[4]))
        s.assertEqual(e['relations'],{'1':'child','2':'acquaintance'})
    def test_no_affair(s): s.a.sim_info.so=[]; run(KISS,s.a,s.b); s.assertEqual(s.n(),0)
    def test_partners_together(s): s.a.sim_info.so=[s.b.sim_info]; run(KISS,s.a,s.b); s.assertEqual(s.n(),0)
    def test_minor(s): s.b.sim_info.is_young_adult_or_older=False; run(KISS,s.a,s.b); s.assertEqual(s.n(),0)
    def test_minor_witness(s): s.w.sim_info.is_young_adult_or_older=False; run(KISS,s.a,s.b); s.assertEqual(s.n(),0)
    def test_relatives(s): s.a.sim_info.genealogy.s=[2]; run(KISS,s.a,s.b); s.assertEqual(s.n(),0)
    def test_rejected(s): run(KISS,s.a,s.b,outcome='f'); s.assertEqual(s.n(),0)
    def test_not_seen(s):
        for k,v in(('sleeping',True),('room',2),('sees',False),('forward',V(0,-1)),('position',V(0,-30)),('level',1)):
            old=getattr(s.w,k); setattr(s.w,k,v); run(KISS,s.a,s.b); setattr(s.w,k,old); s.assertEqual(s.n(),0,k)
    def test_walks_in_later(s):
        s.w.room=2; run('bed_woohoo',s.a,s.b,(1,),ticks=2,mid=lambda:setattr(s.w,'room',1)); s.assertEqual(mem.all_events()[0]['incident'],'woohoo')
    def test_names(s):
        for nm,tg in(('mixer_social_KissCheek_targeted_romance_alwaysOn',()),('mixer_Social_WooHooAsk_Treehouse',(1,)),('bed_WooHoo_Picker',(1,)),
                     ('closetVenue_woohoo',(1,)),('mixer_social_BlowAKiss_targeted_romance_highScore',()),('sim_Chat',()),('mixer_social_KissNeck_targeted_romance_relationship_teen',())):
            run(nm,s.a,s.b,tg); s.assertEqual(s.n(),0,nm)
    def test_merge_and_new(s):
        run(KISS,s.a,s.b); NOW[0]+=60; run('mixer_social_SteamyMakeout_targeted_romance_middleScore',s.a,s.b)
        s.assertEqual([e['incident'] for e in mem.all_events()],['make_out']); NOW[0]+=2000; run(KISS,s.a,s.b); s.assertEqual(s.n(),2)
    def test_save_reload_and_rollback(s):
        run(KISS,s.a,s.b); mem.load(); s.assertEqual(s.n(),1); NOW[0]=500; mem.load(); s.assertEqual(s.n(),0)
    def test_none_parents(s):
        s.w.sim_info.genealogy.p=[None]; s.a.sim_info.genealogy.s=[None]; run(KISS,s.a,s.b); s.assertEqual(mem.all_events()[0]['relations']['1'],'acquaintance')
    def test_cousin(s):
        s.w.sim_info.genealogy.p=[10]; Info(10).genealogy.s=[11]; s.a.sim_info.genealogy.p=[11]; run(KISS,s.a,s.b); s.assertEqual(mem.all_events()[0]['relations']['1'],'cousin')
    def test_reasons_logged(s):
        old=det.log; out=[]; det.log=out.append
        try:
            s.w.forward=V(0,-1); run(KISS,s.a,s.b); run('mixer_social_Hug_targeted_romance',s.a,s.b)
        finally: det.log=old
        text='\n'.join(out); s.assertIn('S3 X [3] did not see it: facing away',text); s.assertIn('not on the list',text); s.assertEqual(s.n(),0)
    def test_names_from_real_log(s):
        for nm,want in (('bed_woohoo','woohoo'),('TURBODRIVER:WickedWhims_AffSocial_Romance_LongKiss','kiss'),('TURBODRIVER:WickedWhims_AffSocial_Romance_PassionateGroping','make_out')):
            mem.clear(); run(nm,s.a,s.b); s.assertEqual([e['incident'] for e in mem.all_events()],[want])
        mem.clear(); s.a.sim_info.genealogy.s=[2]; run('bed_woohoo',s.a,s.b); s.assertEqual(s.n(),0)
        s.a.sim_info.genealogy.s=[]; s.b.sim_info.is_young_adult_or_older=False; run('bed_woohoo',s.a,s.b); s.assertEqual(s.n(),0)
    def test_log_has_ids_type_time(s):
        old=det.log; out=[]; det.log=out.append
        try:
            run(KISS,s.a,s.b); s.a.sim_info.genealogy.s=[2]; run(KISS,s.a,s.b)
        finally: det.log=old
        for part in ('kiss | S1 X [1] + S2 X [2] | day 0 16:40 | seen by 1: S3 X [3]','day 0 16:40 | relatives are not supported',"'witness': 3"):
            s.assertIn(part,'\n'.join(out))
    def test_one_bad_sim_does_not_stop_others(s):
        def boom(o): raise RuntimeError('no sight data')
        bad=Sim(9,0,1); bad.can_see=boom
        run(KISS,s.a,s.b); s.assertEqual([e['witness'] for e in mem.all_events()],[3])
        s.assertTrue(ERR); del ERR[:]
    def test_pairs_command(s):
        out=[]
        sys.modules['sims4.commands']=c=types.ModuleType('sims4.commands'); sys.modules['sims4'].commands=c
        c.CommandType=types.SimpleNamespace(Live=1); c.Command=lambda *a,**k:(lambda f:f); c.CheatOutput=lambda x:out.append
        from witness_drama import drama_commands
        s.w.on_lot=False; drama_commands.drama_pairs(); s.assertEqual(out,['S1 X + S2 X','S1 X + S3 X (off the lot: S3)','End of valid test pairs.'])
class Confront(unittest.TestCase):
    def setUp(s):
        Tests.setUp(s); del SCORES[:]; s.d=dc.director; s.d.reset(); s.msg=[]; AOP.last=None; AOP.refuse=(); AOP.played.clear(); AOP.by.clear()
        s.old=det.show_message; det.show_message=lambda *a:s.msg.append(a)
        Info.get_sim_instance=lambda i:next((x for x in SIMS if x.sim_info is i),None)
        s.w.sim_info.so=[s.a.sim_info]; s.a.sim_info.so=[s.w.sim_info]
        run(KISS,s.a,s.b); s.e,=mem.all_events(); s.w.position=V(0,-20)
    def tearDown(s): det.show_message=s.old; s.assertEqual(ERR,[])
    def tick(s,m=0): NOW[0]+=m; s.d._tick(None)
    def test_waits_walks_then_confronts_once(s):
        s.tick(); s.assertTrue(240<=s.e['confront_at']-NOW[0]<=1440); s.tick(200); s.assertIsNone(s.d.active)
        s.tick(1300); s.assertIs(s.w.pushed,CHAT); s.assertEqual(s.msg,[])
        s.w.position=V(0,4); s.tick(2); s.assertEqual((len(s.msg),s.e['status'],s.e['confronted']),(1,'confronted',1))
        s.rest(); s.assertEqual(s.w.ended,[('n',)]); s.assertEqual(SCORES[0],(3,1,-30)); s.assertIn('decision',s.e); s.tick(5000); s.assertEqual(len(s.msg),1)
    def test_postponed(s):
        s.tick(); dc.make_all_due(); s.tick(); s.tick(60); s.assertEqual(s.w.ended,[('n',)]); s.assertIsNone(s.d.active); s.assertEqual((s.e['status'],s.e['confront_at']),('unresolved',NOW[0]+60))
    def test_busy(s):
        s.tick(); dc.make_all_due(); s.a.sleeping=True; s.tick(); s.assertIsNone(s.d.active); s.a.sleeping=False; SIMS.remove(s.w); s.tick(); s.assertIsNone(s.d.active)
    def test_dead_wait_until_revived(s):
        s.tick(); dc.make_all_due(); s.w.position=V(0,4); s.w.sim_info.is_dead=True; s.tick(); s.assertEqual(s.e['status'],'unresolved')
        s.w.sim_info.is_dead=False; s.tick(2); s.assertEqual(s.e['status'],'confronted')
    def test_strangers_do_not_confront(s):
        s.e['relations']={'1':'acquaintance','2':'household_member'}; s.assertEqual(dc.pending(),[])
    def test_closest_first(s): s.assertEqual(dc.choose_target({'relations':{'1':'friend','2':'child'}}),(2,'child'))
    def rest(s):
        for _ in range(9):
            if AOP.last: AOP.last.is_finishing=True
            s.tick(1)
    def acted(s): return [(i,n.split('_')[2]) for i,n in zip(AOP.by,AOP.played)]
    def test_acts_out_the_talk(s):
        s.a.sim_info.is_selectable=True; s.meet(); s.assertEqual(s.acted(),[(3,'YellAT')]); s.rest(); s.assertEqual(s.w.ended,[]); bd_old=bd.weighted; bd.weighted=lambda w:'forgive'
        try: Dlg.shown[0].click(0)
        finally: bd.weighted=bd_old
        s.rest(); s.assertEqual(s.acted(),[(3,'YellAT'),(1,'Apologize'),(3,'Hug')]); s.assertEqual(s.w.ended,[('n',)]); s.assertFalse(s.d.is_busy())
    def test_kind_actions_are_never_rejected(s):
        chat=types.SimpleNamespace(is_finishing=False,affordance=CHAT); shared=AOP.outcome
        for k in ('support','talk','sorry','shy'): s.assertEqual(an.play(k,s.w,s.a,chat).outcome._actions.animation_ref,'good',k)
        for k in an.HOSTILE: s.assertIs(an.play(k,s.w,s.a,chat).outcome,shared,k)
        n=len(AOP.played); AOP.refuse=drama_config.SCENE_ACTIONS['support']; AOP.outcome=types.SimpleNamespace()
        try: s.assertIsNone(an.play('support',s.w,s.a,chat))
        finally: AOP.outcome=shared
        s.assertEqual(len(AOP.played),n)
    def test_closed_chat_reopened(s):
        s.a.sim_info.is_selectable=True; s.meet(); s.d.performance.chat.is_finishing=True; Dlg.shown[0].click(0); s.rest(); s.rest()
        s.assertEqual([x[1] for x in s.acted()][:2],['YellAT','Apologize']); s.assertEqual(len(AOP.played),3); s.assertFalse(s.d.is_busy())
    def test_chat_closed_on_the_way(s):
        s.tick(); dc.make_all_due(); s.tick(); s.d.chat.is_finishing=True; s.tick(1); s.assertFalse(s.d.chat.is_finishing); s.assertEqual(s.d.restarts,2); s.assertEqual(s.e['status'],'unresolved')
    def test_chat_that_never_stays_open(s):
        s.a.sim_info.is_selectable=True; old=dc.reopen_chat; dc.reopen_chat=lambda *a:None
        try: s.meet(); s.d.performance.chat.is_finishing=True; Dlg.shown[0].click(0); s.rest()
        finally: dc.reopen_chat=old
        s.assertIn('decision',s.e); s.assertFalse(s.d.is_busy())
    def test_unanswered_talk_ends(s): s.a.sim_info.is_selectable=True; s.meet(); s.tick(121); s.assertEqual(s.w.ended,[('n',)]); s.assertFalse(s.d.is_busy())
    def test_no_romance_acted_by_relatives(s):
        s.a.sim_info.genealogy.s=[3]; AOP.played.clear()
        for k in an.ROMANTIC: s.assertIsNone(an.play(k,s.w,s.a,types.SimpleNamespace(is_finishing=False,affordance=CHAT)))
        s.a.sim_info.is_young_adult_or_older=False
        for k in drama_config.SCENE_ACTIONS: s.assertIsNone(an.play(k,s.w,s.a,types.SimpleNamespace(is_finishing=False,affordance=CHAT)))
        s.assertEqual(AOP.played,[])
    def meet(s): s.w.position=V(0,4); s.tick(); dc.make_all_due(); del SCORES[:],Dlg.shown[:]; s.tick(5)
    def test_player_picks_reply(s):
        s.a.sim_info.is_selectable=True; s.meet(); d,=Dlg.shown
        s.assertIs(d.owner,s.a.sim_info); s.assertEqual(len(d.buttons),5); s.assertEqual(s.msg,[])
        d.click(4); s.assertEqual(s.e['reply'],'blame'); s.assertIn(s.e['decision'],('forgive','distance','cut_off'))
        s.assertEqual((len(s.msg),len(Dlg.shown)),(1,1)); s.assertTrue(any('romance' in x for x in SCORES))
    def test_both_players_only_reply_asked(s):
        s.a.sim_info.is_selectable=s.w.sim_info.is_selectable=True; s.meet(); Dlg.shown[0].click(0); s.assertEqual(len(Dlg.shown),1); s.assertEqual(s.e['reply'],'amends')
    def test_player_witness_decides(s):
        s.w.sim_info.is_selectable=True; s.meet(); d,=Dlg.shown; s.assertIs(d.owner,s.w.sim_info); d.click(2)
        s.assertEqual(s.e['decision'],'cut_off'); s.assertIn((3,1,-40,'romance'),SCORES)
    def test_closing_window_is_silence(s):
        s.a.sim_info.is_selectable=True; s.meet(); Dlg.shown[0].click(None); s.assertEqual(s.e['reply'],'silent')
    def test_family_never_changes_romance(s):
        s.e['relations']={'1':'child','2':'acquaintance'}
        for n in range(30): dc.replay_all(); s.tick(); s.tick(500)
        s.w.position=V(0,4); del SCORES[:]
        for n in range(30): dc.replay_all(); s.tick(1); s.rest()
        s.assertGreater(len(SCORES),29); s.assertFalse([x for x in SCORES if len(x)>3])
    def test_answer_after_reload_ignored(s):
        s.a.sim_info.is_selectable=True; s.meet(); NOW[0]-=3; mem.load(); n=len(SCORES); Dlg.shown[0].click(0); s.assertEqual(len(SCORES),n); s.assertNotIn('reply',mem.all_events()[0])
    def test_all_dialogue_formats(s):
        for table in (bd.REPLIES,bd.DECISIONS):
            for by in table.values():
                s.assertEqual(set(by),{'partner','family','friend'})
                for t in by.values(): s.assertNotIn('{',t.format(witness='a',target='b',other='c'))
        s.assertEqual(set(bd.REPLIES),set(drama_config.REPLY_WEIGHTS)); s.assertEqual(set(bd.REPLIES)|{'silent','deny_heard'},set(drama_config.DECISION_WEIGHTS))
    def test_undone_by_not_saving(s):
        s.w.position=V(0,4); s.tick(); dc.make_all_due(); s.tick(5); s.assertEqual(s.e['status'],'confronted')
        NOW[0]-=3; mem.load(); s.assertEqual(mem.all_events()[0]['status'],'unresolved')
    def test_all_lines_format(s):
        for g in dc.LINES.values():
            for t in g: s.assertNotIn('{',t.format(witness='a',target='b',other='c'))
class GossipTests(unittest.TestCase):
    def setUp(s):
        Confront.setUp(s); s.e['status']='confronted'; s.w.position=V(0,-20); del SCORES[:],Dlg.shown[:]; s.g=gs.gossip; s.g.asking=False
        s.a.room=s.b.room=2; s.f=Sim(6,1,-20); s.f.sim_info.genealogy.p=[3]; s.w.sim_info.genealogy.c=[6]
        s.keep=dict(drama_config.GOSSIP_BELIEVE_CHANCE); s.believe(100)
    def tearDown(s): drama_config.GOSSIP_BELIEVE_CHANCE.update(s.keep); Confront.tearDown(s)
    def believe(s,n): drama_config.GOSSIP_BELIEVE_CHANCE.update(betrayed=n,other=n)
    def go(s): gs.make_all_due(); s.g._tick(None)
    def test_tells_family_once(s):
        s.go(); t,=s.e['told']; s.assertEqual((t['sim'],t['by'],t['believed']),(6,3,True)); s.assertEqual(len(s.msg),1); s.go(); s.assertEqual(len(s.e['told']),1)
    def test_waits_first(s): s.g._tick(None); s.assertEqual(s.e['told'],[])
    def test_not_when_overheard_or_apart_or_stranger_or_minor(s):
        s.a.room=1; s.go(); s.assertEqual(s.e['told'],[]); s.a.room=2
        s.f.position=V(9,-20); s.go(); s.assertEqual(s.e['told'],[]); s.f.position=V(1,-20)
        s.f.sim_info.is_young_adult_or_older=False; s.go(); s.assertEqual(s.e['told'],[]); s.f.sim_info.is_young_adult_or_older=True
        s.w.sim_info.genealogy.c=[]; s.f.sim_info.genealogy.p=[]; s.go(); s.assertEqual(s.e['told'],[])
    def test_doubted(s): s.believe(0); s.go(); s.assertFalse(s.e['told'][0]['believed']); s.assertEqual(SCORES,[(3,6,-8)]); s.assertEqual(gs.tellers(s.e),[3])
    def test_betrayed_hears_then_confronts(s):
        s.f.sim_info.so=[s.b.sim_info]; s.e['betrayed']=[6]; s.go(); h=mem.all_events()[-1]
        s.assertEqual((h['witness'],h['observed'],h['relations']['2']),(6,False,'partner')); s.assertFalse(gs.can_spread(h))
        s.f.position=V(1,4); s.d.reset(); s.tick(); dc.make_all_due(); s.tick(); s.assertEqual((h['status'],h['confronted']),('confronted',2))
    def tick(s,m=0): NOW[0]+=m; s.d._tick(None)
    def test_player_choice(s):
        s.w.sim_info.is_selectable=True; s.go(); d,=Dlg.shown; s.assertEqual(s.e['told'],[]); s.g._tick(None); s.assertEqual(len(Dlg.shown),1)
        d.click(1); s.assertEqual(gs.tellers(s.e),[]); s.go(); s.assertEqual(s.e['told'],[])
        s.e['secret']=[]; s.go(); Dlg.shown[-1].click(0); s.assertEqual(len(s.e['told']),1)
    def test_reload_undoes_gossip(s):
        NOW[0]+=10; s.go(); s.assertTrue(s.e['told']); NOW[0]-=5; mem.load(); s.assertEqual(mem.all_events()[0]['told'],[])
    def test_seeing_after_hearing(s):
        mem.remember(6,1,2,'kiss',{},[],5,observed=False); e,new=mem.remember(6,1,2,'kiss',{},[],5); s.assertFalse(new); s.assertTrue(e['observed'])
    def test_lines_format(s):
        n=dict(teller='a',listener='b',a='c',b='d')
        for t in [x for v in gs.lines.TELL.values() for x in v]+list(gs.lines.BELIEVED.values())+list(gs.lines.DOUBTED.values())+[gs.lines.ASK_TITLE,gs.lines.ASK_TEXT,gs.lines.ASK_YES,gs.lines.ASK_NO]: s.assertNotIn('{',t.format(**n))
        for g in dc.HEARD_LINES.values():
            for t in g: s.assertNotIn('{',t.format(witness='a',target='b',other='c'))
class Kind(unittest.TestCase):
    def setUp(s):
        Confront.setUp(s); s.w.sim_info.so=[]; s.a.sim_info.so=[INFOS[4]]; s.e['relations']={'1':'acquaintance','2':'acquaintance'}; s.e['betrayed']=[4]
        s.a.sim_info.gender='f'; s.w.position=V(0,4); del SCORES[:],Dlg.shown[:]
    tearDown=Confront.tearDown
    def tick(s,m=0): NOW[0]+=m; s.d._tick(None)
    def test_attracted_to_opposite_gender(s):
        s.assertEqual(dc.set_mood('attracted'),1); s.assertEqual(s.e['crush'],1); s.a.sim_info.is_selectable=True; s.tick()
        Dlg.shown[0].click(0); s.assertEqual(SCORES,[(3,1,12),(3,1,30,'romance')]); s.assertEqual((s.e['reply'],s.e['decision']),('welcome','attracted'))
    def test_no_attraction_when_not_allowed(s):
        for obj,k,v in ((s.a.sim_info,'gender','m'),(s.a.sim_info,'is_young_adult_or_older',False),(s.w.sim_info,'is_young_adult_or_older',False),(s.w.sim_info.genealogy,'s',[1]),(s.w.sim_info,'so',[s.a.sim_info])):
            old=getattr(obj,k); setattr(obj,k,v); s.assertEqual(dc.set_mood('attracted'),0,k); s.assertNotIn('crush',s.e); setattr(obj,k,old)
    def test_only_the_cheater_attracts(s):
        s.assertEqual(dc.set_mood('attracted'),1); s.a.sim_info.so=[]; s.b.sim_info.so=[INFOS[4]]
        s.assertEqual(dc.set_mood('attracted'),0); s.assertNotIn('crush',s.e); s.assertEqual(s.e['attitude'],'hurt')
    def test_fellow_witnesses_never_attract(s):
        F=pr.are_fellow_witnesses; me,crush=s.w.sim_id,s.a.sim_id
        s.assertEqual(dc.set_mood('attracted'),1); s.assertFalse(F(me,crush))
        x=dict(s.e,id=50,witness=crush,couple=list(s.e['couple'])[::-1],observed=False); mem._events.append(x)
        s.assertFalse(F(me,crush)); x['observed']=True; s.assertTrue(F(me,crush)); s.assertTrue(F(crush,me))
        s.assertIsNone(pr.crush_of(s.e)); x['couple']=[8,9]; s.assertFalse(F(me,crush)); s.assertEqual(pr.crush_of(s.e),crush); mem._events.remove(x)
    def test_rechecked_at_the_scene(s):
        dc.set_mood('attracted'); s.w.sim_info.genealogy.s=[1]; s.tick(); s.assertEqual(SCORES,[]); s.assertEqual(s.msg,[])
    def test_family_supportive_without_romance(s):
        s.e['relations']={'1':'child','2':'acquaintance'}; dc.set_mood('supportive')
        for n in range(20): s.tick(); dc.set_mood('supportive')
        s.assertTrue(SCORES); s.assertFalse([x for x in SCORES if len(x)>3 or x[2]<0])
    def test_betrayed_always_hurt(s):
        s.e['betrayed']=[3]
        for m in ('supportive','attracted',None): pr.set_attitude(s.e,m); s.assertEqual(s.e['attitude'],'hurt')
    def test_random_mix(s):
        drama_config.SUPPORTIVE_CHANCE=drama_config.ATTRACTED_CHANCE=25; seen=set()
        for n in range(300): pr.set_attitude(s.e); seen.add(s.e['attitude'])
        drama_config.SUPPORTIVE_CHANCE=drama_config.ATTRACTED_CHANCE=0; s.assertEqual(seen,set(pr.ATTITUDES))
    def test_lines(s):
        for a in ('supportive','attracted'):
            s.assertEqual(set(pr.lines.REPLIES[a]),set(drama_config.KIND_REPLY_WEIGHTS[a])); s.assertEqual(set(pr.lines.REPLIES[a]),set(drama_config.KIND_FRIENDSHIP[a]))
            for t in list(pr.lines.OPENINGS[a])+list(pr.lines.REPLIES[a].values()): s.assertNotIn('{',t.format(witness='a',target='b',other='c'))
class Romance(unittest.TestCase):
    tick=Kind.tick
    def setUp(s):
        Kind.setUp(s); s.r=sr.romance; s.r.clear(); AOP.played.clear(); AOP.refuse=(); AOP.forced.clear(); AOP.by.clear(); BITS.clear(); s.a.sim_info.is_selectable=True
        dc.set_mood('attracted'); s.tick(); Dlg.shown.pop().click(0); s.d.reset(); del SCORES[:],s.msg[:]; AOP.played.clear(); AOP.by.clear(); s.w.ended=[]
    def tearDown(s): s.r.clear(); Kind.tearDown(s)
    def step(s,button):
        sr.make_all_due(); s.r._tick(None); s.r._tick(None)
        if button is not None: Dlg.shown.pop().click(button)
    def rest(s):
        for _ in range(4):
            if AOP.last: AOP.last.is_finishing=True
            NOW[0]+=1; s.r._tick(None)
    def test_interrupted_kiss_replayed(s):
        sr.make_kiss_due(); s.step(None); AOP.last.is_finishing=True; AOP.last.finishing_type='FinishingType.DISPLACED'; s.r._tick(None)
        s.assertNotIn('kiss_reaction',s.e); s.r._tick(None); s.assertEqual(AOP.played,[KISS]*2); s.rest(); s.assertIn('kiss_reaction',s.e)
    def test_displaced_after_result_counts(s):
        sr.make_kiss_due(); s.step(None); AOP.last.is_finishing=True; AOP.last.finishing_type='FinishingType.DISPLACED'; AOP.last.global_outcome_result='s'; s.r._tick(None); s.assertIn('kiss_reaction',s.e)
    def test_chat_reopened_once_a_minute(s):
        old=dc.reopen_chat; n=[]; dc.reopen_chat=lambda *a:n.append(1)
        try: s.r.chat=types.SimpleNamespace(is_finishing=True); s.r._act('kiss',s.w,s.a); s.r.show.tick(); s.r.show.tick(); s.assertEqual(len(n),1)
        finally: dc.reopen_chat=old
    def test_no_reaction_without_a_kiss(s):
        sr.make_kiss_due(); s.step(None)
        for _ in range(12):
            if s.r.scene: AOP.last.is_finishing=True; AOP.last.finishing_type='FinishingType.SOCIALS'; s.r._tick(None)
        s.assertIsNone(s.r.scene); s.assertEqual(len(AOP.played),4); s.assertNotIn('kiss_reaction',s.e); s.assertEqual(SCORES,[]); s.assertEqual(s.e['romance'],{'step':1,'next_at':NOW[0]+60})
    def kiss(s,reaction):
        old=bd.weighted; bd.weighted=lambda w:reaction
        try:
            s.step(None); AOP.last.is_finishing=True; s.r._tick(None)
        finally: bd.weighted=old
    def test_full_story(s):
        s.step(0); s.rest(); s.assertEqual(s.w.ended,[('n',)]); s.kiss('kiss_back'); s.rest(); s.step(0); s.rest()
        A=drama_config.ROMANCE_ACTIONS; s.assertEqual(AOP.played,[A[k][0] for k in ('tease','kiss','kiss_back')]); s.assertEqual(s.w.pushed.__name__,A['makeout'][0]); s.assertEqual(AOP.by,[3,3,1]); s.assertEqual(sr.waiting(),[]); s.assertEqual(BITS,[MET])
    def test_kiss_never_asks_and_waits(s):
        s.step(0); s.rest(); s.step(None); s.assertEqual(Dlg.shown,[]); s.assertEqual(AOP.played[-1],KISS); n=len(AOP.played); s.r._tick(None); s.assertEqual(len(AOP.played),n)
        NOW[0]+=31; s.r._tick(None); s.assertEqual(len(AOP.played),n+1); s.assertEqual(AOP.by[-1],1)
    def test_shy_goes_on(s): s.step(0); s.rest(); s.kiss('shy'); s.assertEqual(s.e['romance']['step'],2); s.assertIn((3,1,10,'romance'),SCORES)
    def test_action_end_closes_chat(s): s.step(0); AOP.last.is_finishing=True; s.r._tick(None); s.assertEqual(s.w.ended,[('n',)])
    def test_forced_when_refused(s):
        s.step(0); s.rest(); AOP.refuse=drama_config.ROMANCE_ACTIONS['kiss']; s.step(None); s.assertEqual(AOP.forced,[KISS])
    def test_forced_never_for_relative_or_minor(s):
        s.step(0); s.rest(); AOP.refuse=drama_config.ROMANCE_ACTIONS['kiss']; AOP.played.clear()
        s.a.sim_info.is_young_adult_or_older=False; s.assertIsNone(an.play('kiss',s.w,s.a,types.SimpleNamespace(is_finishing=False,affordance=CHAT))); s.a.sim_info.is_young_adult_or_older=True
        s.w.sim_info.genealogy.s=[1]; s.assertIsNone(an.play('kiss',s.w,s.a,types.SimpleNamespace(is_finishing=False,affordance=CHAT))); sr.make_kiss_due(); s.step(None); s.assertEqual(AOP.played,[])
    def test_closed_chat_retried_then_postponed(s):
        sr.make_all_due(); s.r._tick(None)
        for n in range(3): s.r.chat.is_finishing=True; s.r._tick(None); s.assertFalse(s.r.chat.is_finishing)
        s.r.chat.is_finishing=True; s.r._tick(None); s.assertIsNone(s.r.scene); s.assertEqual(len(sr.waiting()),1)
    def test_hate_slaps_like_kisses(s):
        SLAP=drama_config.SCENE_ACTIONS['slap'][0]
        for track in (None,'romance'):
            for score,first in ((-30,SLAP),(-29,KISS)):
                HAVE[track]=score; AOP.played.clear(); AOP.by.clear(); s.msg.clear()
                try:
                    s.assertEqual(sr.make_kiss_due(),1); s.step(None); s.rest(); s.rest()
                finally: HAVE.clear()
                s.assertEqual(AOP.played[0],first); s.assertIsNone(s.r.scene); s.assertEqual(len(s.msg),1)
                if first==SLAP: s.assertEqual((AOP.by,'YellAT' in AOP.played[1],s.e['kiss_reaction']),([3,1],True,'slap')); s.assertNotIn('romance',s.e); s.assertIn('S2',s.msg[0][2]); s.assertNotIn('{',s.msg[0][2])
        for x in list(sr.romance_lines.SLAP['text'])+list(sr.romance_lines.SLAP['after'])+[sr.romance_lines.SLAP['title']]: s.assertNotIn('{',x.format(witness='a',target='b',other='c'))
    def test_super_is_pushed_not_forced(s):
        chat=types.SimpleNamespace(is_finishing=False,affordance=CHAT); A=drama_config.ROMANCE_ACTIONS; old=A['makeout']
        try:
            for names in ((MOVE,),MOVE):
                A['makeout']=names; s.w.pushed=None; s.assertIsNotNone(an.play('makeout',s.w,s.a,chat)); s.assertEqual(s.w.pushed.__name__,MOVE)
        finally: A['makeout']=old
        n=[]; s.w.push_super_affordance=lambda *a:n.append(a); s.assertIsNotNone(an.play('makeout',s.w,s.a,chat)); s.assertEqual((len(n),AOP.played,AOP.forced),(1,[A['makeout'][1]],[]))
        AOP.played.clear(); AOP.refuse=A['makeout']; s.assertIsNone(an.play('makeout',s.w,s.a,chat)); s.assertEqual((len(n),AOP.played,AOP.forced),(2,[],[])); AOP.refuse=()
        s.a.sim_info.is_young_adult_or_older=False; s.assertIsNone(an.play('makeout',s.w,s.a,chat)); s.assertEqual(len(n),2)
        x=Super(); x.is_finishing=True; x.finishing_type='F.KILLED'; s.assertFalse(an.was_interrupted(x))
    def test_popup_says_what_failed(s):
        chat=types.SimpleNamespace(is_finishing=False,affordance=CHAT); A=drama_config.ROMANCE_ACTIONS['makeout']; s.a.sim_info.is_selectable=True
        s.msg.clear(); an.play('makeout',s.w,s.a,chat); s.assertEqual(s.msg,[])
        s.w.push_super_affordance=lambda *a:None; an.play('makeout',s.w,s.a,chat); m,=s.msg
        s.assertEqual(m[1],'S3 -> S1: makeout'); s.assertEqual(m[2],'Tried Make a Move. Failed: the game gave no reason.\nUsed Steamy Makeout instead.')
        s.msg.clear(); AOP.refuse=A; an.play('makeout',s.w,s.a,chat); s.assertEqual(s.msg[0][2].count('Tried'),10); s.assertTrue(s.msg[0][2].endswith('Nothing could be played.')); s.assertNotIn('_',s.msg[0][2])
        s.msg.clear(); ds._values['try_messages']=False
        try: an.play('makeout',s.w,s.a,chat); s.assertEqual(s.msg,[])
        finally: ds._values.clear(); AOP.refuse=()
        R=an._plain_reason; s.assertIn('related',R('Not available because it violates the incest rules.')); s.assertIn('WickedWhims',R('<EnqueueResult: Subject is in sex. <ExecuteResult: False: (None)>>')); s.assertEqual(R('Too far away'),'Too far away')
        s.msg.clear(); AOP.refuse=drama_config.ROMANCE_ACTIONS['kiss']; an.play('kiss',s.w,s.a,chat); AOP.refuse=(); s.assertTrue(s.msg[0][2].endswith('Played Passionate Kiss anyway.'))
    def test_log_uses_names(s):
        big=213384082362139936; Info(big)
        s.assertEqual(drama_log.with_names('told %d'%big),'told S%d X'%big)
        s.assertEqual(drama_log.with_names('S1 X [%d] c: [%d]'%(big,big)),'S1 X [%d] c: [S%d X]'%(big,big))
        s.assertEqual(drama_log.with_names('friendship 66.41874694824219'),'friendship 66.41874694824219'); s.assertEqual(drama_log.with_names('%d.'%big),'S%d X.'%big)
        n=s.e['id']; s.assertEqual(drama_log.with_names('ROMANCE memory #%d kiss'%n),'ROMANCE memory #%d [S3 X -> S1 X] kiss'%n)
        crush=s.e.pop('crush'); s.assertEqual(drama_log.with_names('memory #%d'%n),'memory #%d [S3 X about S1 X + S2 X]'%n); s.e['crush']=crush
        s.assertEqual(drama_log.with_names('memory #999'),'memory #999'); s.assertEqual(drama_log.with_names('x %d'%(big+1)),'x Unknown Sim %d'%(big+1))
        old=an.log; got=[]; an.log=got.append
        try: an.play('makeout',s.w,s.a,types.SimpleNamespace(is_finishing=False,affordance=CHAT))
        finally: an.log=old
        s.assertIn('ANIMATION started %s (S3 X -> S1 X)'%MOVE,got)
    def test_commands_log_names(s):
        class Cmd:
            def __init__(c,*a,**k): pass
            def __call__(c,f): return f
        m=mod('sims4.commands',Command=Cmd,CommandType=types.SimpleNamespace(Live=1),CheatOutput=lambda c:shown.append); shown=[]; sys.modules['sims4'].commands=m
        from witness_drama import drama_commands as c
        old=c.log,c.log_error,c.sims4.commands; got=[]; c.log=got.append; c.log_error=lambda w:ERR.append((w,sys.exc_info())); c.sims4.commands=m
        try:
            c.drama_kiss(); s.assertEqual(got[0],'COMMAND drama.kiss (version {}): 1 ready'.format(c.__version__)); c.drama_status(); s.assertIn(c.__version__,got.pop()); s.assertIn('S3 X -> S1 X, next step: kiss',got[1]); s.assertNotIn('must wait',got[1])
            s.assertTrue(any('S3 X -> S1 X' in x for x in shown)); shown.clear(); got.clear(); s.a.sleeping=True; c.drama_romance(); s.assertIn('must wait: S1 X is asleep',got[1])
            got.clear(); c.drama_gossip(); s.assertTrue(got[0].startswith('COMMAND drama.gossip'))
            s.e['relations']['2']='friend'
            for f in (c.drama_confront,c.drama_again,lambda:c.drama_mood('hurt')): got.clear(); f(); s.assertTrue(got)
            s.assertIn('S3 X will talk to S2 X (hurt)',got[1]); shown.clear(); c.drama_mood('attracted'); s.assertEqual(len(shown),2); s.assertIn('1 witness(es) are now attracted',shown[0]); s.assertIn('S3 X is attracted to S1 X',shown[1])
        finally: c.log,c.log_error,c.sims4.commands=old
    def test_running_story_of_fellow_witnesses_ends(s):
        x=dict(s.e,id=50,witness=s.e['crush'],status='confronted'); x.pop('romance'); mem._events.append(x)
        sr.make_kiss_due(); x.pop('romance',None); s.r._tick(None); s.assertNotIn('romance',s.e); s.assertIsNone(s.r.scene); s.assertEqual(AOP.played,[])
    def test_kiss_command(s): s.assertEqual(sr.make_kiss_due(),1); s.step(None); s.assertEqual(AOP.played,[KISS])
    def test_all_forced_names_known(s):
        for k,n in drama_config.ROMANCE_FORCED.items(): n is None or s.assertIn(n,drama_config.ROMANCE_ACTIONS[k])
    def test_waits_between_steps(s): s.r._tick(None); s.assertIsNone(s.r.scene); s.step(0); s.rest(); s.r._tick(None); s.assertIsNone(s.r.scene)
    def test_scolding_ends_it(s):
        s.step(0); s.rest(); s.kiss('scold'); s.assertEqual(AOP.played[-1],drama_config.ROMANCE_ACTIONS['scold'][0]); s.assertNotIn('romance',s.e); s.assertIn((3,1,-15,'romance'),SCORES); s.rest(); s.assertIsNone(s.r.scene)
    def test_closing_window_is_refusal(s):
        sr.make_all_due(); s.r._tick(None); s.r._tick(None); Dlg.shown.pop().click(None); s.assertEqual(AOP.played,[]); s.assertNotIn('romance',s.e)
    def test_not_today_can_retry(s): s.step(0); s.rest(); s.kiss('shy'); s.rest(); s.step(1); s.assertEqual(len(sr.waiting()),1)
    def test_next_animation_tried(s):
        s.step(0); s.rest(); AOP.refuse=drama_config.ROMANCE_ACTIONS['kiss'][:1]; s.step(None); s.assertEqual(AOP.played[-1],drama_config.ROMANCE_ACTIONS['kiss'][1])
    def test_relative_or_minor_never(s):
        s.w.sim_info.genealogy.s=[1]; s.step(None); s.assertEqual((AOP.played,Dlg.shown,sr.waiting()),([],[],[]))
        s.w.sim_info.genealogy.s=[]; s.e['romance']={'step':1,'next_at':0}; s.a.sim_info.is_young_adult_or_older=False; s.step(None); s.assertEqual((AOP.played,Dlg.shown),([],[]))
    def test_decline_starts_nothing(s): sr.begin_story({}, 'decline'); e={}; sr.begin_story(e,'decline'); s.assertEqual(e,{})
    def test_npc_answers(s):
        s.a.sim_info.is_selectable=False; s.step(None); s.assertEqual(Dlg.shown,[]); s.assertEqual(len(s.msg),1)
    def test_lines(s):
        for k in sr.STEPS:
            w=sr.romance_lines.SCENES[k]
            for t in list(w['text'])+[v for n,v in w.items() if n!='text']: s.assertNotIn('{',t.format(witness='a',target='b'))
class Settings(unittest.TestCase):
    tick=Kind.tick
    def setUp(s): ds._values.clear(); Kind.setUp(s)
    def tearDown(s): ds._values.clear(); Kind.tearDown(s)
    def test_saved_and_bad_file(s):
        ds.change('npc_stories',False); ds.load(); s.assertFalse(ds.get('npc_stories')); s.assertTrue(ds.get('my_choices'))
        old=ds.log_error; ds.log_error=lambda w:None
        for bad in ('{oops','[]','{"npc_stories":"x"}'):
            open(ds._file_name(),'w').write(bad); ds.load(); s.assertTrue(ds.get('npc_stories'))
        ds.log_error=old; os.remove(ds._file_name())
    def test_npc_stories_off(s):
        ds._values['npc_stories']=False; dc.set_mood('attracted'); s.tick(); s.assertEqual((s.e['status'],s.msg),('unresolved',[]))
        s.w.sim_info.is_selectable=True; s.tick(); s.assertEqual(s.e['status'],'confronted')
    def test_npc_messages_off(s):
        ds._values['npc_messages']=False; dc.set_mood('attracted'); s.tick(); s.assertEqual((s.e['status'],s.msg),('confronted',[])); s.assertTrue(SCORES)
    def test_my_choices_off(s):
        ds._values['my_choices']=False; s.a.sim_info.is_selectable=True; dc.set_mood('attracted'); s.tick(); s.assertEqual(Dlg.shown,[]); s.assertEqual(len(s.msg),1)
unittest.main()
