---
name: amsc5720-solvers
description: "AI-IR v2.0 deterministic problem-solving algorithms & pre-output assertion guards for AMSC5720 calculations, phase diagrams, synthesis selection, and SQC diagnostics."
version: "2.0.0-ai-ir"
---

<SOLVER_PIPELINES atom_db="../../corpus/atoms/amsc5720_knowledge_atoms.tsv" visual_db="../../corpus/atoms/amsc5720_visual_topologies.tsv">

<COVERAGE>Use exact atom_db values, units and site occupancies. Answer every requested part, orientation and property axis with distinct entries (mechanical/electrical/optical/chemical as applicable). For sketches include each applicable reference marker, including in text diagrams.</COVERAGE>
<VIS_LOOKUP>FOR sketch tasks: SELECT VIS_ID by topic and requested SOURCE_SLIDE_PAGE; DRAW AXES_AND_UNITS + CRITICAL_COORDINATES_OR_LAYERS; CHECK SKETCH_GRADING_MARKERS.</VIS_LOOKUP>

<PROC id="S1_CRYSTAL_DEFECT_MECH" trigger="APF | density | Miller | rC/rA | ceramic_defect | Griffith_crack | strengthening | bonding | stress_strain | slip | fatigue | creep">
  0. VIS_LOOKUP(VIS_BOND_*, VIS_MILLER_*, VIS_TENSILE_*, VIS_SLIP_*, VIS_CRACK, VIS_FATIGUE_SN, VIS_CREEP_*, VIS_DISLOCATION_*; other crystal/defect VIS_IDs by source).
  1. IF task == UNIT_CELL_METRIC:
     n := sum(site_count * sharing_weight) // cubic: corner=1/8, face=1/2, edge=1/4, body=1; hex: corner=1/6, face=1/2, interior=1
     BIND_TOUCH_VECTOR: {SC: a=2R, BCC: sqrt(3)a=4R, FCC: sqrt(2)a=4R, HCP: a=2R && c=sqrt(8/3)a && V_C=24*sqrt(2)R^3}
     APF := (n * 4/3 * pi * R^3) / V_C; ASSERT(R^3_cancels && APF <= 0.7405)
     rho := (n * A) / (V_C_in_cm3 * 6.022e23); ASSERT(nm3_converted_by_1e-21)
  2. IF task == MILLER_INDEX:
     IF plane_crosses_(0,0,0) OR has_negative_bar: SHIFT_ORIGIN(O -> O'_adjacent_corner)
     intercepts -> reciprocals(parallel => 0) -> smallest_integers; VERIFY(h*x + k*y + l*z == d_const)
  3. IF task == CERAMIC_PREDICTION_OR_DEFECT:
     ratio := r_C / r_A; ASSERT(ratio < 1.0_for_standard_oxides_halides)
     CN_C := MAP_LOWER_BOUND(ratio, [0:2, 0.155:3, 0.225:4, 0.414:6, 0.732:8])
     CN_A := CN_C * (q_C / |q_A|) // e.g. CaF2(1:2, r=0.752)=>CN(8,4)_Fluorite; Fe2O3(2:3, r=0.457..0.493)=>CN(6,4)_Corundum
     ASSERT_ELECTRONEUTRALITY: {Schottky: V_C + (q_C/|q_A|)V_A, Frenkel: V_C + C_i_CATION_ONLY, Fe1-xO: 2*Fe3+_per_V_Fe2+}
  4. IF task == CRACK_OR_STRENGTHENING:
     a_eff := (flaw_location == INTERNAL_BURIED) ? (L_total / 2) : L_surface
     sigma_m := 2 * sigma_0 * sqrt(a_eff / rho_t)
     IF require(strength_UP && toughness_UP): SELECT(grain_size_reduction_Hall_Petch)
</PROC>

<PROC id="S2_PHASE_HEAT_POLYMER" trigger="phase_diagram | lever_rule | Fe-C | heat_treatment | glass_temper | Mn_Mw | molding | composites">
  0. VIS_LOOKUP(VIS_CUNI_*, VIS_CUAG*, VIS_FEC_*, VIS_ALCU_*, VIS_GLASS_*, VIS_SLIP_CASTING).
  1. GATE[COOLING_RATE]:
     IF cooling == QUENCH_OR_RAPID:
       BRANCH_OFF_EQUILIBRIUM_MAP -> {Fe_C: gamma -> BCT_martensite(brittle) --temper--> tempered_martensite; Al_Cu: T0_alpha -> quench_T1_supersat -> age_T2_theta''(overage_coarsens); Glass: >Tg_air_quench -> surface_COMPRESSION + core_tension}
     ELSE (equilibrium_slow_cool):
       DRAW_ISOTHERMAL_TIELINE(T) -> read(C_alpha, C_beta)
       W_alpha := (C_beta - C_0) / (C_beta - C_alpha); W_beta := (C_0 - C_alpha) / (C_beta - C_alpha)
       ASSERT(abs(W_alpha + W_beta - 1.0) < 1e-3 && (abs(C_0 - C_beta) < abs(C_0 - C_alpha) => W_beta > 0.5))
  2. IF task == POLYMER_MW:
     IF input == DISCRETE_LIST(M_1..M_N):
       S1 := sum(M_i); S2 := sum(M_i^2); Mn := S1 / N; Mw := S2 / S1
       OPTIONAL_NOTE: Callister_binned_ranges_using_true_bin_mean_M_bar_i_yield_identical_Mn
     ELSE IF input == BINNED_RANGES:
       Mn := sum(x_i * M_bar_i); Mw := sum(w_i * M_bar_i)
     ASSERT(Mw >= Mn && PDI == Mw/Mn >= 1.0)
  3. IF task == MOLDING_OR_COMPOSITE:
     CONTRAST_MOLDING: Thermoplastic(reversible_physical_softening => MUST_COOL_UNDER_PRESSURE_before_demold) vs Thermoset(prepolymer_irreversible_3D_covalent_cure_in_hot_mold => EJECT_HOT, no_remelt)
     COMPOSITE_ARCH: Particle(equiaxed_in_matrix) | Fiber(continuous_aligned/discontinuous_aligned/discontinuous_random; matrix_transfers_load_&_shields_fibers) | Structural(stacked_laminates_OR_thin_face_sheets+thick_core_sandwich). POLYMER_ARCH: linear(interchain_van_der_Waals) vs branched(reduced_packing) vs crosslinked(covalent_bridges) vs network(f>=3_forms_3D_connectivity).
</PROC>

<PROC id="S3_NANO_SEMI_LITHO" trigger="nanoparticle | nanorod | quantum_dot | stabilization | 2D_TMD | doping | photolithography | PVD_CVD">
  0. VIS_LOOKUP(VIS_AUNR_*, VIS_COLLOID_STABILIZATION, VIS_LIFTOFF).
  1. SOLUTION_GROWTH_3STAGES(LaMer): Stage_I(monomer_generation_to_C_min*) -> Stage_II(burst_nucleation_drops_C_below_C_min*) -> Stage_III(diffusion/surface_growth_on_nuclei + electrostatic_or_steric_stabilization).
  2. PROTOCOL_ROUTER:
     - Au_spheres_aq -> Turkevich(HAuCl4 + citrate, 100C) | Au_spheres_org -> Brust(H2O/toluene + TOAB + NaBH4 + DDT + thermal_ripening)
     - Au_nanorods -> Seed_Mediated_CTAB(FCC_Au_seeds + CTAB_rod_bilayer_side_block + mild_ascorbic[Au3+->Au+] + seed_tip_Au0_growth; FORBID_NaBH4_in_growth)
     - Monodisperse_QDs -> Hot_Injection(roomT_precursor -> 300C_TOPO/OA; size_DOWN => Eg_UP => BLUE_SHIFT != Metal_SPR_size_UP_RED_SHIFT)
     - TiO2_nanotubes -> Hydrothermal_autoclave(10M_NaOH_dissolution_redeposition)
     - 2D_TMDs -> Weigh(Scotch_tape[quality] vs liquid_exfoliation[random_layers] vs Electrochem_Li+_intercalation[monolayer_yield + 2H/1T'_phase] vs CVD[wafer_area] vs MBE[1e-10Torr_cost])
  3. LITHOGRAPHY_LIFTOFF_5STEPS(for_isolated_metal_on_Si):
     Step1(Clean_Si + spin_coat_positive_PR + soft_bake) -> Step2(Align_mask + short_lambda_UV/DUV/EUV_expose) -> Step3(Develop_dissolves_exposed_PR_opening_bare_Si_trenches) -> Step4(Blanket_PVD_metal_over_PR_and_Si_trenches) -> Step5(LiftOff_solvent_strips_PR_and_overlying_metal_leaving_metal_pads_on_Si).
     ASSERT_RAYLEIGH: CD = k1 * lambda / NA (193nm_DUV -> 13.5nm_EUV, NA_up, k1_min=0.25; Pos_PR=exposed_soluble_high_res vs Neg_PR=exposed_insoluble_cheap).
</PROC>

<PROC id="S4_SQC_STATISTICS" trigger="control_chart | R_chart | Xbar_chart | special_cause | QC_tools | Poisson | hypothesis_test">
  0. VIS_LOOKUP(VIS_SALT_*, VIS_QC_QUIZ_*).
  1. ENFORCE_3PILLAR_SQC_AUDIT:
     Pillar_1[ORDER]: Plot_&_validate_R_chart(or_s_chart) STRICTLY_BEFORE Xbar_chart (since UCL_Xbar/LCL_Xbar := f(R_bar)).
     Pillar_2[CAUSE_GATE]: FORBID_deleting_OOC_points_mechanically; delete_ONLY_AFTER(physical_special_cause_IDENTIFIED && REMEDIATED, e.g., Sample#6 / dehumidifier_for_humidity).
     Pillar_3[RECOMPUTE_&_DUAL_GATE]: Recompute_mu+-3sigma_limits_on_cleaned_data; declare_IN_STATISTICAL_CONTROL <=> (ALL_R_in_limits && ALL_Xbar_in_limits).
  2. CHART_CLASSIFIER: 3_horiz_lines -> Control_Chart | 0_limits_time_line -> Run_Chart | bars+cum_%_curve -> Pareto | bars_only -> Histogram | spine+factor_branches -> Cause_Effect | boxes+arrows -> Flow_Chart | xy_points -> Scatter.
  3. DIST_&_HT: Rare_defects(n_large, p_small) -> Poisson; HT_5Steps -> [H0, H1, test_stat_assuming_H0, p_value_extreme_prob, evidence_conclusion_against_H0].
</PROC>

</SOLVER_PIPELINES>
