import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const errors = [];

// 1. Validate Print Formats
const pfDir = path.join(root, "consbiz/consbiz/print_format");
const expectedPFs = [
	"subcontract_claim",
	"subcontract_variation",
	"retention_invoice",
	"retention_release",
	"concrete_usage",
	"equipment_borrowing",
];
for (const name of expectedPFs) {
	const dir = path.join(pfDir, name);
	for (const f of ["__init__.py", `${name}.json`, `${name}.html`]) {
		const p = path.join(dir, f);
		if (!fs.existsSync(p)) errors.push(`Missing print format file: ${path.relative(root, p)}`);
	}
	const jp = path.join(dir, `${name}.json`);
	if (fs.existsSync(jp)) {
		const meta = JSON.parse(fs.readFileSync(jp, "utf8"));
		if (meta.standard !== "Yes" || meta.module !== "ConsBiz") {
			errors.push(`Invalid Print Format metadata in ${name}.json`);
		}
	}
}

// 2. Validate Script Reports
const rptDir = path.join(root, "consbiz/consbiz/report");
const expectedReports = [
	"boq_vs_actual_cost",
	"subcontract_summary",
	"retention_aging",
	"saraban_response_sla",
];
for (const name of expectedReports) {
	const dir = path.join(rptDir, name);
	for (const f of ["__init__.py", `${name}.json`, `${name}.py`, `${name}.js`, `test_${name}.py`]) {
		const p = path.join(dir, f);
		if (!fs.existsSync(p)) errors.push(`Missing report file: ${path.relative(root, p)}`);
	}
	const jp = path.join(dir, `${name}.json`);
	if (fs.existsSync(jp)) {
		const meta = JSON.parse(fs.readFileSync(jp, "utf8"));
		if (meta.report_type !== "Script Report" || meta.is_standard !== "Yes" || meta.module !== "ConsBiz") {
			errors.push(`Invalid Report metadata in ${name}.json`);
		}
	}
}

// 3. Validate Service Worker JS syntax inside consbiz/web_push.py
const wp = fs.readFileSync(path.join(root, "consbiz/web_push.py"), "utf8");
const swMatch = wp.match(/SERVICE_WORKER\s*=\s*"""([\s\S]*?)"""/);
if (!swMatch) {
	errors.push("Could not find SERVICE_WORKER in consbiz/web_push.py");
} else {
	try {
		new vm.Script(swMatch[1], { filename: "service_worker.js" });
	} catch (err) {
		errors.push(`Invalid SERVICE_WORKER JS syntax: ${err.message}`);
	}
}

// 4. Validate hooks.py daily reminder registration
const hooks = fs.readFileSync(path.join(root, "consbiz/hooks.py"), "utf8");
if (!hooks.includes("consbiz.reminders.send_daily_reminders")) {
	errors.push("consbiz.reminders.send_daily_reminders not registered in hooks.py");
}

if (errors.length) {
	console.error("Phase 4 checks FAILED:");
	for (const e of errors) console.error("  -", e);
	process.exit(1);
}
console.log(
	`Phase 4 checks pass (${expectedPFs.length} print formats, ${expectedReports.length} reports, SW syntax, scheduler hook).`
);
