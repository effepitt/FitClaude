"""Collegamento OSC con il tapis-roulant (ponte tools/tapis/ftms_ponte.py), usato da 16_audio_camminata.py.

Variabili di BP_Camminata (nei Details dell'attore):
- UsaTapis (falso di default): all'avvio crea il server OSC e il client dei comandi;
- IPAscolto/PortaAscolto (0.0.0.0:8000, tutte le interfacce): dove Unreal riceve i dati del tapis. Con 127.0.0.1
  il plugin OSC si lega invece all'indirizzo di rete del Mac e i pacchetti inviati a 127.0.0.1 non arrivano;
- IPPonte/PortaComandi (127.0.0.1:8001): dove Unreal manda i comandi;
- PendenzaTapis: ultima pendenza ricevuta (%).
Messaggi ricevuti (float): /fitclaude/tapis/velocita -> VelocitaTapis (SpeedKmh la segue nel Tick di BP_Camminata,
scendendo al massimo di RallentamentoTapis km/h al secondo: allo STOP la console passa subito a 0 ma il nastro rallenta), /fitclaude/tapis/pendenza -> PendenzaTapis;
gli altri indirizzi (distanza, tempo, battito, ...) per ora si ignorano.
Comandi: funzione ComandoTapis(Nome, Valore) -> /fitclaude/comando/<Nome> Valore (es. velocita 5, pendenza 2, stop 0).
Funzioni generate: AvviaTapis (chiamata dal BeginPlay se UsaTapis), RiceviOSC (legata a OnOscMessageReceived), ComandoTapis.
"""
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
BEL = unreal.BlueprintEditorLibrary


def _pins(n):
    i = BT.get_node_infos([n])[0]
    return {p.name: p for p in i.input_pins}, {p.name: p for p in i.output_pins}


def _funzione(bp, nome, parametri):
    """Grafo funzione con parametri tipizzati; se esiste già si svuota (tranne ingresso/uscita)."""
    esistenti = [str(f.get_editor_property("name")) for f in BT.list_functions(bp)]
    g = BT.add_function_graph(bp, nome)
    if nome not in esistenti:
        for pn, pt in parametri:
            if isinstance(pt, str): BT.add_function_param(g, pn, pt, True)
            else: BT.add_struct_function_param(g, pn, pt, True)
    for n in BT.find_nodes(g, ''):
        if not isinstance(n, (unreal.K2Node_FunctionEntry, unreal.K2Node_FunctionResult)): BT.delete_node(n)
    return g


def prepara(bp, ensure_var):
    for n, t in [('UsaTapis', 'bool'), ('PendenzaTapis', 'float'), ('VelocitaTapis', 'float'), ('IPAscolto', 'string'), ('PortaAscolto', 'int'),
                 ('IPPonte', 'string'), ('PortaComandi', 'int')]:
        ensure_var(bp, n, t)
    ensure_var(bp, 'ServerOSC', None, obj_class=unreal.OSCServer)
    ensure_var(bp, 'ClientOSC', None, obj_class=unreal.OSCClient)
    if 'MsgOSC' not in [str(v) for v in BEL.list_member_variable_names(bp)]:
        BT.add_struct_variable(bp, 'MsgOSC', unreal.OSCMessage.static_struct())
    for n in ['ServerOSC', 'ClientOSC', 'MsgOSC', 'VelocitaTapis']:
        BEL.set_blueprint_variable_instance_editable(bp, n, False)

    g = _funzione(bp, 'RiceviOSC', [('Message', unreal.OSCMessage.static_struct()), ('IPAddress', 'string'), ('Port', 'int')])
    BT.write_graph_dsl(g, '''
(fn RiceviOSC (Message IPAddress Port)
  (bind a (Audio|OSC|ConvertOSCAddressToString (Audio|OSC|GetOSCMessageAddress Message)))
  (bind (v ok) (Audio|OSC|GetOSCMessageFloatAtIndex :Message Message :Index 0))
  (if (Utilities|String|EqualExactly(String) :A a :B "/fitclaude/tapis/velocita")
    (Variables|Default|SetVelocitaTapis v))
  (if (Utilities|String|EqualExactly(String) :A a :B "/fitclaude/tapis/pendenza")
    (Variables|Default|SetPendenzaTapis v)))''')

    g = _funzione(bp, 'ComandoTapis', [('Nome', 'string'), ('Valore', 'float')])
    BT.write_graph_dsl(g, '''
(fn ComandoTapis (Nome Valore)
  (if (Variables|Default|GetUsaTapis)
    (Audio|OSC|ClearOSCMessage :Message (Variables|Default|GetMsgOSC))
    (Audio|OSC|SetOSCMessageAddress :Message (Variables|Default|GetMsgOSC)
      :Address (Audio|OSC|ConvertStringtoOSCAddress :String (Utilities|String|Append :A "/fitclaude/comando/" :B Nome)))
    (Audio|OSC|AddFloattoOSCMessage :Message (Variables|Default|GetMsgOSC) :Value Valore)
    (Audio|OSC|SendOSCMessage :self (Variables|Default|GetClientOSC) :Message (Variables|Default|GetMsgOSC))))''')

    g = _funzione(bp, 'AvviaTapis', [])
    BT.write_graph_dsl(g, '''
(fn AvviaTapis ()
  (Variables|Default|SetServerOSC (Audio|OSC|CreateOSCServer :ReceiveIPAddress (Variables|Default|GetIPAscolto) :Port (Variables|Default|GetPortaAscolto)
    :bMulticastLoopback false :bStartListening true :ServerName "FitClaudeTapis" :Outer self))
  (Variables|Default|SetClientOSC (Audio|OSC|CreateOSCClient :SendIPAddress (Variables|Default|GetIPPonte) :Port (Variables|Default|GetPortaComandi)
    :ClientName "FitClaudeComandi" :Outer self))
  (Development|PrintString :InString "Tapis: in ascolto OSC" :bPrintToScreen false))''')
    BEL.compile_blueprint(bp)
    cdo = unreal.get_default_object(BEL.generated_class(bp))
    for n, v in [('UsaTapis', False), ('IPAscolto', '0.0.0.0'), ('PortaAscolto', 8000), ('IPPonte', '127.0.0.1'), ('PortaComandi', 8001)]:
        cdo.set_editor_property(n, v)
    print('tapis_osc: funzioni', [str(f.get_editor_property("name")) for f in BT.list_functions(bp)])


def collega(bp):
    """Da chiamare dopo la scrittura DSL dell'EventGraph, il cui BeginPlay contiene (if UsaTapis (AvviaTapis)).
    Dopo la chiamata ad AvviaTapis inserisce il nodo Assign OnOscMessageReceived sul ServerOSC; il suo evento
    chiama RiceviOSC. Il DSL non sa creare nodi Assign/delegate, quindi si costruisce a mano."""
    g = BT.get_graph(bp, 'EventGraph')
    avvia = [n for n in BT.find_nodes(g, '') if BT.get_node_infos([n])[0].type_id.endswith('|AvviaTapis')]
    assert len(avvia) == 1, f'AvviaTapis nel BeginPlay: {len(avvia)}'
    avvia = avvia[0]
    prima = set(n.get_name() for n in BT.find_nodes(g, ''))
    srv = BT.create_node(g, 'Variables|Default|GetServerOSC', unreal.IntPoint(300, 6200))
    BT.create_node(g, 'Audio|OSC|AssignOnOscMessageReceived', unreal.IntPoint(600, 6000))
    nuovi = [n for n in BT.find_nodes(g, '') if n.get_name() not in prima]
    asg = next(n for n in nuovi if isinstance(n, unreal.K2Node_AssignDelegate))
    rev = next(n for n in nuovi if isinstance(n, unreal.K2Node_CustomEvent))
    BT.set_node_position(rev, unreal.IntPoint(900, 6300))
    ric = BT.create_node(g, _tipo(g, 'RiceviOSC'), unreal.IntPoint(1300, 6300))
    c = BT.connect_pins
    then = _pins(avvia)[1]['then']
    dopo = list(then.connected_pins)
    for d in dopo: BT.break_pins(then.pin_id, d)
    c(then.pin_id, _pins(asg)[0]['execute'].pin_id)
    for d in dopo: c(_pins(asg)[1]['then'].pin_id, d)
    c(_pins(srv)[1]['ServerOSC'].pin_id, _pins(asg)[0]['self'].pin_id)
    c(_pins(rev)[1]['then'].pin_id, _pins(ric)[0]['execute'].pin_id)
    for k in ['Message', 'IPAddress', 'Port']:
        c(_pins(rev)[1][k].pin_id, _pins(ric)[0][k].pin_id)
    print('tapis_osc: collegato dopo AvviaTapis, prima seguiva', len(dopo), 'nodo/i')


def _tipo(g, nome):
    t = [str(getattr(x, 'type_id', x)) for x in BT.find_node_types(g, nome)]
    t = [x for x in t if x.endswith('|' + nome) and not x.startswith('Class|')]   # Class|...: altri Blueprint
    return t[0]
