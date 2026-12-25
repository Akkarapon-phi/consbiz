// หน้า (view) ของแอปหน้างาน → component (ชื่อตรงกับ ROUTES ใน sections.js)
// สโตร์
import Home from "./views/store/Home.vue";
import Receive from "./views/store/Receive.vue";
import ReceiveForm from "./views/store/ReceiveForm.vue";
import ReceiptView from "./views/store/ReceiptView.vue";
import Issue from "./views/store/Issue.vue";
import Borrow from "./views/store/Borrow.vue";
import BorrowDetail from "./views/store/BorrowDetail.vue";
import BorrowNew from "./views/store/BorrowNew.vue";
import Stock from "./views/store/Stock.vue";
// สโตร์ มือถือแบบใหม่
import { looks } from "../shared/mobile/looks.js";
import StoreHome from "./mobile/StoreHome.vue";
import StoreReceive from "./mobile/StoreReceive.vue";
import StoreReceiveForm from "./mobile/StoreReceiveForm.vue";
import StoreReceipt from "./mobile/StoreReceipt.vue";
import StoreIssue from "./mobile/StoreIssue.vue";
import StoreBorrow from "./mobile/StoreBorrow.vue";
import StoreReturn from "./mobile/StoreReturn.vue";
import StoreLoan from "./mobile/StoreLoan.vue";
import StoreStock from "./mobile/StoreStock.vue";
// ควบคุมงาน
import WorkHome from "./views/work/WorkHome.vue";
import ReportForm from "./views/work/ReportForm.vue";
import ReportView from "./views/work/ReportView.vue";
import Reports from "./views/work/Reports.vue";
import Inspections from "./views/work/Inspections.vue";
import Concrete from "./views/work/Concrete.vue";
import ConcreteForm from "./views/work/ConcreteForm.vue";
import Rebar from "./views/work/Rebar.vue";
import RebarPlan from "./views/work/RebarPlan.vue";
// ควบคุมงาน มือถือแบบใหม่ (ฟอร์มรายงาน หน้าดูรายงาน และใบเทคอนกรีต สลับหน้าตาในไฟล์ของตัวเอง)
import MobileWorkHome from "./mobile/WorkHome.vue";
import WorkReports from "./mobile/WorkReports.vue";
import WorkConcrete from "./mobile/WorkConcrete.vue";
import WorkInspections from "./mobile/WorkInspections.vue";
import WorkRebar from "./mobile/WorkRebar.vue";
// โครงการ มือถือแบบใหม่ (เอกสาร Look-ahead และทรัพยากร สลับหน้าตาในไฟล์ของตัวเอง)
import PmHomePhone from "./mobile/PmHome.vue";
import PmPlan from "./mobile/PmPlan.vue";
// แผนงาน
import PmHome from "./views/pm/PmHome.vue";
import PmInfo from "./views/pm/PmInfo.vue";
import Plan from "./views/pm/Plan.vue";
import PlanEdit from "./views/pm/PlanEdit.vue";
import Lookahead from "./views/pm/Lookahead.vue";
import PmDocs from "./views/pm/PmDocs.vue";
import ProjectDocForm from "./views/project_docs/ProjectDocForm.vue";
import ProjectDocView from "./views/project_docs/ProjectDocView.vue";
// ทรัพยากร
import Resources from "./views/resources/Resources.vue";
// การเงิน
import Finance from "./views/finance/Finance.vue";

// งานที่มอบหมาย
import TodoForm from "./views/todo/TodoForm.vue";
import TodoItem from "./views/todo/TodoItem.vue";
import TodoAll from "./views/todo/TodoAll.vue";
import TodoToday from "./views/todo/TodoToday.vue";

export default {
	todo: TodoToday,
	"todo-all": TodoAll,
	"pm-todo": TodoAll,
	"todo-item": TodoItem,
	"todo-form": TodoForm,
	home: looks(Home, StoreHome),
	receive: looks(Receive, StoreReceive),
	"receive-form": looks(ReceiveForm, StoreReceiveForm),
	receipt: looks(ReceiptView, StoreReceipt),
	issue: looks(Issue, StoreIssue),
	concrete: looks(Concrete, WorkConcrete),
	"concrete-form": ConcreteForm,
	rebar: looks(Rebar, WorkRebar),
	"rebar-plan": RebarPlan,
	borrow: looks(Borrow, StoreBorrow),
	"borrow-detail": looks(BorrowDetail, StoreReturn),
	"borrow-new": looks(BorrowNew, StoreLoan),
	stock: looks(Stock, StoreStock),
	work: looks(WorkHome, MobileWorkHome),
	reports: looks(Reports, WorkReports),
	"report-form": ReportForm,
	"report-view": ReportView,
	inspections: looks(Inspections, WorkInspections),
	pm: looks(PmHome, PmHomePhone),
	"pm-info": PmInfo,
	plan: looks(Plan, PmPlan),
	"plan-edit": PlanEdit,
	lookahead: Lookahead,
	"pm-docs": PmDocs,
	"pm-doc": ProjectDocView,
	"pm-doc-form": ProjectDocForm,
	"site-doc": ProjectDocView,
	"site-form": ProjectDocForm,
	resources: Resources,
	"resource-supply": Resources,
	"resource-people": Resources,
	"resource-gantt": Resources,
	"resource-monthly": Resources,
	finance: Finance,
};
