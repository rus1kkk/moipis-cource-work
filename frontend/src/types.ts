export interface Role {
  code: string;
  name: string;
}

export interface Me {
  id: number;
  login: string;
  employee_name: string | null;
  department: string | null;
  is_superuser: boolean;
  roles: string[];
}

export interface StateInfo {
  id: number;
  code: string;
  name: string;
  color: string;
  is_final: boolean;
}

export interface TransitionOption {
  id: number;
  code: string;
  name: string;
  to_state: StateInfo;
  allowed: boolean;
  denied_reason: string | null;
  requires_comment: boolean;
  allowed_roles: Role[];
}

export interface HistoryEntry {
  id: number;
  entity_type: string;
  object_id: number;
  from_state_name: string | null;
  to_state_name: string;
  to_state_color: string;
  transition_name: string | null;
  user_name: string;
  comment: string;
  created_at: string;
}

export interface EquipmentModel {
  id: number;
  name: string;
  designation: string;
  description: string;
  manufacturer: number | null;
  manufacturer_name: string | null;
}

export interface EquipmentInstance {
  id: number;
  model: number;
  model_name: string;
  model_designation: string;
  serial_number: string | null;
  inventory_number: string | null;
  commissioning_date: string | null;
  department: number | null;
  department_name: string | null;
  location: string;
  operating_condition: string;
}

export interface MaintenanceWork {
  id: number;
  instance: number;
  instance_label: string;
  model_name: string;
  plan: number | null;
  plan_name: string | null;
  position: number | null;
  work_type: number;
  work_type_name: string;
  work_category: "PLANNED" | "UNPLANNED";
  category_display: string;
  planned_start: string | null;
  planned_end: string | null;
  actual_start: string | null;
  actual_end: string | null;
  state: number;
  state_info: StateInfo;
  description: string;
  created_at: string;
  assignments: Assignment[];
  material_consumptions: MaterialConsumption[];
  labor_consumptions: LaborConsumption[];
  is_overdue: boolean;
}

export interface MaterialConsumption {
  id: number;
  work: number;
  material: number;
  material_name: string;
  unit_symbol: string;
  quantity: string;
}

export interface LaborConsumption {
  id: number;
  work: number;
  employee: number;
  employee_name: string;
  labor_hours: string;
}

export interface Assignment {
  id: number;
  work: number;
  employee: number;
  employee_name: string;
  assignment_role: "PERFORMER" | "INSPECTOR";
  role_display: string;
}

export interface MaintenancePlan {
  id: number;
  name: string;
  period_start: string;
  period_end: string;
  description: string;
  state: number;
  state_info: StateInfo;
  created_by: number | null;
  created_by_name: string | null;
  created_at: string;
  works_count: number;
}

export interface WorkflowState {
  id: number;
  workflow: number;
  code: string;
  name: string;
  description: string;
  color: string;
  is_initial: boolean;
  is_final: boolean;
  sort_order: number;
  is_active: boolean;
  is_used: boolean;
}

export interface WorkflowTransition {
  id: number;
  workflow: number;
  code: string;
  name: string;
  from_state: number;
  from_state_name: string;
  from_state_code: string;
  to_state: number;
  to_state_name: string;
  to_state_code: string;
  allowed_roles: Role[];
  requires_comment: boolean;
  is_active: boolean;
}

export interface Workflow {
  id: number;
  code: string;
  name: string;
  entity_type: "WORK" | "PLAN" | "FAULT";
  description: string;
  is_active: boolean;
  states?: WorkflowState[];
  transitions?: WorkflowTransition[];
}

export interface WorkflowGraph {
  workflow: Workflow;
  nodes: {
    id: number;
    code: string;
    name: string;
    color: string;
    is_initial: boolean;
    is_final: boolean;
  }[];
  edges: { id: number; name: string; from: number; to: number; roles: string[] }[];
}

export interface Diagnosis {
  id: number;
  instance: number;
  instance_label: string;
  employee: number | null;
  employee_name: string | null;
  work: number | null;
  diagnosis_date: string;
  conclusion: string;
  measurements: Measurement[];
}

export interface Measurement {
  id: number;
  diagnosis: number;
  model_parameter: number;
  parameter_name: string;
  unit_symbol: string | null;
  measured_value: string | null;
  measured_text: string;
  is_within_norm: boolean | null;
  measurement_date: string;
}

export interface ModelParameter {
  id: number;
  model: number;
  parameter: number;
  parameter_name: string;
  unit_symbol: string | null;
  data_type: "NUMERIC" | "TEXT" | "BOOLEAN";
  is_required: boolean;
  restrictions: {
    id: number;
    min_value: string | null;
    max_value: string | null;
    allowed_value: string;
    description: string;
  }[];
}

export interface DetectedFault {
  id: number;
  instance: number;
  instance_label: string;
  work: number | null;
  fault_type: number | null;
  fault_type_name: string | null;
  detection_date: string;
  description: string;
  state: number;
  state_info: StateInfo;
}

export interface Regulation {
  id: number;
  model: number;
  model_name: string;
  model_designation: string;
  name: string;
  version: string;
  description: string;
  valid_from: string | null;
  valid_to: string | null;
  positions: RegulationPosition[];
}

export interface RegulationPosition {
  id: number;
  regulation: number;
  work_type: number;
  work_type_name: string;
  sequence_number: number;
  interval_value: string | null;
  interval_unit: string;
  description: string;
  required_materials: {
    id: number;
    material: number;
    material_name: string;
    unit_symbol: string | null;
    quantity: string;
  }[];
  required_labors: {
    id: number;
    labor: number;
    labor_name: string;
    labor_intensity: string;
  }[];
}

export interface SummaryReport {
  total_works: number;
  completed_works: number;
  in_progress_works: number;
  overdue_works: number;
  completion_rate: number;
  works_by_state: {
    state__code: string;
    state__name: string;
    state__color: string;
    state__is_final: boolean;
    count: number;
  }[];
  open_faults: number;
  materials_consumption: { material__name: string; material__unit__symbol: string; total: string }[];
  labor_consumption: { employee__full_name: string; total: string }[];
  materials_by_work: {
    work_id: number;
    work__work_type__name: string;
    material__name: string;
    material__unit__symbol: string;
    quantity: string;
  }[];
  labor_by_work: {
    work_id: number;
    work__work_type__name: string;
    employee__full_name: string;
    labor_hours: string;
  }[];
  written_off_works: number;
  recent_transitions: {
    entity_type: string;
    object_id: number;
    from_state__name: string | null;
    to_state__name: string;
    to_state__color: string;
    created_at: string;
    user__login: string | null;
  }[];
  equipment_total: number;
}

export interface WorkType {
  id: number;
  name: string;
  description: string;
}

export interface Employee {
  id: number;
  full_name: string;
  department: number | null;
  department_name: string | null;
  profession: string;
  qualification: string;
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}
