"""Report-grounded landing page for MALIBU-TOPIA. Presentation only."""
from pathlib import Path
import streamlit as st

ASSETS = Path(__file__).resolve().parent / 'assets'


def report_image(filename, caption):
    path = ASSETS / filename
    if path.is_file():
        st.image(str(path), caption=caption, use_container_width=True)
    else:
        st.warning(f'Missing report illustration: assets/{filename}. Restore the assets folder from the update package.')


def go_to(workspace):
    # Button callbacks run before the sidebar radio is instantiated on rerun.
    st.session_state.workspace = workspace


def workspace_buttons(prefix):
    a, b, c = st.columns(3)
    a.button('Open stakeholder workspace →', key=prefix+'_stakeholder', on_click=go_to, args=('Stakeholder',), use_container_width=True)
    b.button('Open engineering workspace →', key=prefix+'_engineer', on_click=go_to, args=('Engineer',), use_container_width=True)
    c.button('Evaluate risk & treatment →', key=prefix+'_treatment', on_click=go_to, args=('Risk evaluation & treatment',), use_container_width=True)


def render_case_study():
    st.header('Case study description')
    st.caption('START HERE  ·  Project context, physical mechanism and decision-support workflow')
    left, right = st.columns([1.05, 1], gap='large')
    with left:
        st.subheader('A railway tunnel that cannot avoid a fault')
        st.markdown('''Imagine being commissioned to design a new high-speed railway tunnel. The proposed alignment intersects a geological fault, and alternative alignments are impractical. The question is not simply whether an earthquake will occur, but **whether external seismic shaking can mobilise the fault, deform the railway infrastructure and produce unacceptable consequences.**

The MALIBU-TOPIA case investigates this mechanism and asks whether the conventional reinforced-concrete design should be supplemented by deformation-accommodating measures.''')
        st.info('The geology is hypothetical, based on Corridor B of the Leggett Tunnel Game. The Firenze–Bologna high-speed railway is an infrastructure analogue, not evidence that the hypothetical fault exists on the actual line.')
    with right:
        report_image('fault_tunnel.png', 'Report Figure 3 / cover: fault–tunnel interaction, schematic and not to scale.')
    a, b, c, d = st.columns(4)
    a.metric('Tunnel length', '5.50 km')
    b.metric('Nominal speed', '300 km/h')
    c.metric('Local repair boundary', '60 m')
    d.metric('Reference period', '100 years')
    st.caption('Original report assumptions and system boundaries; the assessment horizon is editable elsewhere in the dashboard.')

    st.divider()
    st.subheader('What this dashboard is designed to do')
    st.markdown('''The **Dynamic Geotechnical Risk Management System (DGRMS)** translates the report’s ISO 31000 risk management framework and probabilistic Performance-Based Design (PBD) chain into an interactive research prototype. It connects engineering inputs, expected consequences, stakeholder risk criteria and mitigation decisions in a shared assessment.''')
    a, b, c = st.columns(3, gap='medium')
    with a:
        with st.container(border=True):
            st.markdown('**Stakeholder**')
            st.write('Set risk allowances, required availability and financial assumptions; compare current expected losses with the criteria.')
    with b:
        with st.container(border=True):
            st.markdown('**Engineer**')
            st.write('Revise hazard, geological and mechanical inputs, damage thresholds and consequences; recalculate and inspect the PBD chain.')
    with c:
        with st.container(border=True):
            st.markdown('**Risk evaluation & treatment**')
            st.write('Test a target reduction in track deformation, compare residual risks and assess avoided direct repair loss against an entered mitigation cost.')
    workspace_buttons('case_top')

    st.divider()
    st.subheader('01 · Geological and infrastructure setting')
    map_col, context_col = st.columns([0.85, 1.15], gap='large')
    with map_col:
        report_image('corridor_b_map.png', 'Report Figure 1: Corridor B geological map. Source: Leggett Tunnel Game, supplied educational material.')
    with context_col:
        st.markdown('''The selected alignment crosses an interpreted discontinuity between boreholes **BH11 and BH7**. The educational investigation records indicate clay/silt fault gouge, foliated and fractured rock, and uncertainty in groundwater conditions. These factors motivate a mechanical assessment of fault sliding.

The longitudinal section indicates approximately **500–543 m of cover** and an apparent fault dip of roughly **52–53°**. A nominal true dip near 55° is reconstructed using an assumed section-to-strike angle, not directly measured. Groundwater pressure and fault strength at tunnel depth remain uncertain.''')
        st.markdown('**System boundary**')
        st.write('Direct restoration is modelled within a maximum 60 m zone, while damage there is assumed to interrupt both tracks and service through the entire tunnel. The original report uses a provisional local reference asset value of €4.5 million, not a verified whole-tunnel cost.')
    report_image('longitudinal_section.png', 'Report Figure 2: longitudinal geological section, including the interpreted fault between BH11 and BH7. Source: Leggett Tunnel Game.')

    st.divider()
    st.subheader('02 · From earthquake to consequences')
    st.markdown('''The fault is assumed mechanically stable before shaking and non-seismogenic; this does not establish actual tectonic inactivity. The reference event is an externally generated earthquake. Its surface peak ground acceleration (PGA) is the triggering intensity measure, not the imposed displacement itself.''')
    items = [
        ('Reference event / IM', 'External earthquake; reference surface PGA (g).'),
        ('Risk agent', 'Permanent mechanical displacement of the existing fault.'),
        ('Vulnerable element', 'Local tunnel lining, double-track system and supports.'),
        ('Engineering demand / EDP', 'Maximum absolute permanent vertical D1 track deviation (mm).'),
        ('Damage states / DS', 'Ordered damage proxies DS0–DS4 in the original model.'),
        ('Decision variables / DV', 'Direct repair expenditure (€) and complete service interruption (days).'),
    ]
    for i in range(0, len(items), 2):
        for col, (title, text) in zip(st.columns(2), items[i:i+2]):
            with col:
                with st.container(border=True):
                    st.markdown(f'**{title}**')
                    st.write(text)
    report_image('system_response.png', 'Report Section 4.2.2.2: conceptual scheme of seismic loading, fault stability, fault displacement, track deformation and consequences.')
    st.caption('The original schematic is conceptual: the displayed damage thresholds are representative medians of probabilistic damage functions, not deterministic structural failure boundaries. The D1 response is a simplified proxy, not a measured track profile.')
    with st.expander('How the PBD calculation works'):
        st.markdown('''**IM → EDP → DS → DV.** Seismic intensity scenarios and their annual occurrence rates are combined with simulated mechanical response conditional on initial fault stability. Damage functions translate track deformation into damage exceedance probabilities; fragility and individual damage-state probabilities are then combined with repair costs and closure durations. The scenario-specific expected losses are weighted by occurrence rates and accumulated over the selected horizon.''')
        st.latex(r'R_j(T)=T\sum_{k=1}^{10}\nu_k\sum_i P(DS=i\mid IM_k)\,DV_{j,i}')
        st.caption('Original constant-cost, undiscounted case; the stakeholder workspace additionally supports financial valuation of repair costs. The formula is an expected cumulative loss, not a maximum event loss.')

    st.divider()
    st.subheader('03 · How the dashboard connects decisions')
    st.markdown('The intended interaction is a feedback cycle, rather than a one-way calculation. Engineers update the evidence and model; stakeholders review tolerability; treatment options are assessed and the next review can revise the assumptions or targets.')
    # Native Streamlit columns keep the workflow readable without custom JS or dependencies.
    steps = [
        ('1 · Set criteria', 'Stakeholder: horizon, tolerable expenditure and availability.'),
        ('2 · Recalculate', 'Engineer: hazard, response, damage and consequences.'),
        ('3 · Evaluate', 'Compare expected repair cost and downtime with current allowances.'),
        ('4 · Treat & review', 'Test EDP reduction, inspect residual risks and revisit criteria or inputs.'),
    ]
    for col, (title, text) in zip(st.columns(4), steps):
        with col:
            with st.container(border=True):
                st.markdown(f'**{title}**')
                st.write(text)
    st.markdown('**↻ Feedback:** monitoring evidence / revised stakeholder priorities → update criteria or engineering inputs → reassess → review residual risk.')
    st.caption('The prototype supports manual, session-based updates. No live sensors, automated field monitoring, role authentication or actual stakeholder consultation are implemented.')
    with st.expander('Monitoring and review concept'):
        st.write('The report proposes surface and underground seismic observations, fault-zone piezometers, displacement transducers, lining convergence and strain measurements, D1 track surveys, and records of repair expenditure and interruption. Future observations could inform manual model revisions. Post-earthquake protective actions remain governed by applicable railway procedures independently of this prototype.')

    st.divider()
    st.subheader('04 · Candidate risk treatment')
    left, right = st.columns([1, 1], gap='large')
    with left:
        report_image('articulated_lining.png', 'Report Figure 17: continuous lining versus proposed articulated lining with flexible joints and adapted track support (schematic).')
    with right:
        st.markdown('''A deformation-accommodating articulated lining is investigated to reduce the transfer of fault displacement to the track. The proposed treatment changes **vulnerability through system response**, not regional seismic hazard.

In the original report, the assumed transfer coefficient changes from 0.70 to 0.40, a target EDP reduction of about 42.9%. This is an unverified performance target, not a measured property. The dashboard allows the target to be changed and its modelled consequences compared.''')
    st.subheader('Original report benchmark · mean hazard, 100 years')
    a, b = st.columns(2)
    a.metric('Expected direct repair loss', '€7.03k', '€2.34k after treatment', delta_color='off')
    b.metric('Expected service interruption', '0.362 days', '0.124 days after treatment', delta_color='off')
    st.caption('Static original-report values (untreated and candidate treatment), not the active session results. The sidebar displays the latest completed untreated assessment against current criteria.')
    st.warning('Scope: direct local repair and complete tunnel service interruption caused by the modelled fault-slip mechanism only. Human injury, derailment, other shaking damage, wider network losses and other hazards are excluded. Results are conditional research scenarios, not safety certification or verified treatment performance.')
    st.markdown('**Ready to explore?** Select a workspace below or use the sidebar. Engineering changes require submitting the recalculation form; stakeholder criteria can be updated without rerunning the mechanical model.')
    workspace_buttons('case_bottom')
    st.caption('Source: Godwin Emmanuel Bandawa, MALIBU-TOPIA individual project final report, Sections 1–3, 4.2.2.2 and 6–7; University of Florence, academic year 2026–2027. Report figures reproduced from the supplied document.')
