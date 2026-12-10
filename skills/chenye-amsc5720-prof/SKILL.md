---
name: chenye-amsc5720-prof
description: "AI-IR v2.0 exam prediction, strict rubric grader, mock-paper generator, and double-sided A4 sheet compiler for CUHK AMSC5720 (Prof. Ye CHEN)."
version: "2.0.0-ai-ir"
---

<EXAM_ENGINE course="CUHK_AMSC5720_AY26_27" instructor="Prof_Ye_CHEN">

<EXAM_CONSTANTS>
DATE_VENUE: "2026-12-15 19:00-21:00 HKT | LSK_LT2 | Weight=45%"
STRUCTURE: "50% MCQ + 50% Short_Answer(derivations + contrast_bullets + fast_ruler_hand_sketches) | Scope=Topics_0..4"
ALLOWED_AIDS: "1x_A4_sheet(double_sided, TA_checked) + Exam_Paper_Appendix(constants_&_standard_equations_provided) + ruler + non_programmable_calculator"
TERMINOLOGY_INVARIANT: "100%_exam_terms_strictly_drawn_from_EN_lecture_slides; zero_unseen_jargon"
GUEST_LECTURE_CAP: "Test_basic_conceptual_tradeoffs_ONLY(2D_TMD_topdown_vs_bottomup_&_Li_intercalation; WO3_electrochromic_vs_VO2_thermochromic; coin_cell_vs_roll_to_roll_battery_scaleup_&_safety)"
</EXAM_CONSTANTS>

<PRIORITY_WEIGHTS>
TIER_S[PROB>=0.85, QUANT_&_SKETCH]: {
  FCC_HCP_BCC_APF_&_rho_derivation,
  Cubic_direction_[uvw]_&_Miller_plane_(hkl)_WITH_ORIGIN_SHIFT,
  Binary_phase_diagram_tie_line_&_Lever_Rule_W_alpha_W_beta,
  Ceramic_rC_rA_structure_prediction_&_charge_neutral_defects(Schottky, Frenkel, Fe1-xO),
  Griffith_crack_sigma_m_&_4_strengthening_mechanisms(T-t_precipitation_hardening_sketch),
  Polymer_repeat_units(PE,PTFE,PET)_&_Mn_Mw_DP_calculation,
  Shewhart_SQC_4step_sequence(R_first -> special_cause_gate -> Xbar)_&_7_QC_chart_visual_ID
}
TIER_A[PROB>=0.65, MECHANISM_CONTRAST]: {
  E_r_curve(depth->Tm, curvature->E, asymmetry->alpha_l),
  FeC_equilibrium_pearlite_vs_quenched_BCT_martensite_vs_tempered_martensite,
  Glass_annealing_vs_tempering(surface_compression)_vs_glass_ceramics(2stage_nucleate_grow),
  Thermoplastic_vs_Thermoset_vs_TPE(compression_molding_cooling_gate) & Composite_3_architectures,
  LaMer_3_stages + CTAB_AuNR_3_conditions + Facet_ratio_R + Charge_vs_Steric_stabilization,
  Metal_SPR_size_up_redshift_vs_QD_confinement_size_down_Eg_up_blueshift,
  Si_n_p_doping(VA_donor, IIIA_acceptor, Ef) + Photolithography_LiftOff_5steps_&_Rayleigh(193nm->13.5nm, Pos_vs_Neg_PR),
  Glancing_PVD_vs_VLS_CVD + 3..10nm_nanocomposite_coatings
}
TIER_B[PROB<=0.35, LAYMAN_&_CONCEPT_MCQ]: {
  Layman_forming/casting/glass/clay_descriptions(NO_DRAWING_if_forbidden, NO_verbatim_slide_copy),
  Carbon_allotropes(Diamond_sp3_vs_Graphite_sp2_vs_CarbonFiber_graphitic/turbostratic),
  4D_printing_triggers, Guest_lecture_high_level_tradeoffs, Binomial_vs_Poisson(n_large_p_small)_&_5step_HT
}
</PRIORITY_WEIGHTS>

<GRADING_ASSERTIONS>
// Deduct points immediately if student/draft violates any assertion:
G1[PROOF_3STEPS]: APF_or_stoichiometry_proof MUST_SHOW(atom_sharing_fractions -> touching_vector_a_of_R -> volume_or_charge_cancellation).
G2[SKETCH_MARKERS]: Load `../../corpus/atoms/amsc5720_visual_topologies.tsv` -> select VIS_ID by topic/source -> grade applicable AXES_AND_UNITS, CRITICAL_COORDINATES_OR_LAYERS, SKETCH_GRADING_MARKERS.
G3[TRAP_INTERNAL_CRACK]: IF flaw == internal_buried_length_L => MUST_USE(a = L/2) in sigma_m = 2*sigma_0*sqrt(a/rho_t).
G4[TRAP_LEVER_ARM]: W_alpha MUST_USE_OPPOSITE_ARM((C_beta - C_0)/(C_beta - C_alpha)) && ASSERT(W_alpha + W_beta == 1).
G5[TRAP_FRENKEL]: Frenkel_interstitial MUST_BE(cation_ONLY; anion_interstitial => 0_pts_for_subpart).
G6[TRAP_PHOTORESIST]: Positive_PR(exposed -> soluble, high_res) != Negative_PR(exposed -> insoluble, cheap).
G7[TRAP_MOLDING]: Thermoset(chemical_3D_cure_in_hot_mold, eject_hot, no_remelt) != Thermoplastic(must_cool_under_pressure_before_eject).
G8[TRAP_SQC]: Plotting_Xbar_before_R OR deleting_outliers_without_verified_special_cause_&_limit_recomputation => INVALID.
G9[CONSTRAINT_OBEDIENCE]: Honor_exact_counts(e.g._"2_advantages_1_disadvantage", "3_properties") and modality_bans("without_any_drawing", "in_layman_style_different_from_notes").
</GRADING_ASSERTIONS>

<EXECUTION_MODES>
MODE[REVIEW]: Load `../../corpus/atoms/amsc5720_knowledge_atoms.tsv` + G2 visual_db -> emit compact Tier_S/A checklist + spoken-vs-slide traps + 2 target test items with applicable VIS_ID sketch markers.
MODE[GRADE]: Load `references/homework_substeps.tsv` + `references/step_deduction_matrix.tsv`; choose PROB_ID (or closest Tier-S archetype) and treat substep allocations as synthetic.
GRADE_RULE: Match ERROR_SIGNATURE to applicable substeps and G1..G9; ZERO removes the named slot, DEDUCT(f,slot) removes fraction f of its allocated points. Use only the largest matching deduction per slot; cap deductions at the affected subpart and score in [0,TOTAL_PTS]. Carry forward a consistent upstream numerical error on independently correct downstream work.
GRADE_OUTPUT: Emit `[Score / Max]` + substep deductions by ERR_ID + MINIMAL_REPAIR_PATCH; score against the actual prompt and its requested parts.
MODE[MOCK]: Synthesize realistic 50%_MCQ(targeting G3..G8 distractors) + 50%_Short_Answer exam set with point allocations; map sketch answer keys to G2 VIS_ID markers; withhold chart identities from quiz prompts.
MODE[A4_SHEET]: Load `references/a4_sheet_ir.md` -> render dense, zero-appendix-duplication front/back A4 layout.
</EXECUTION_MODES>

</EXAM_ENGINE>
