// หน้าของงานที่มอบหมาย ใช้ใน bundle หลัก (site_app/views.js) และแอพพนักงาน (self_app.bundle.js)
import TodoAll from "./TodoAll.vue";
import TodoForm from "./TodoForm.vue";
import TodoItem from "./TodoItem.vue";
import TodoToday from "./TodoToday.vue";

export default { todo: TodoToday, "todo-all": TodoAll, "todo-item": TodoItem, "todo-form": TodoForm };
