// CRUD Manager

const managers = {};

class EntityManager {
  constructor(entityKey) {
    this.entity = ENTITIES[entityKey];
    this.entityKey = entityKey;
    this.container = null;
    this.items = [];
    this.deps = {};
    managers[entityKey] = this;
  }

  async init() {
    const containerId = `${this.entity.name.toLowerCase()}-list-container`;
    this.container = document.getElementById(containerId);
    if (!this.container) return;

    await this.loadDeps();
    await this.loadItems();
    this.render();

    const addButton = document.getElementById(`add-${this.entity.name.toLowerCase()}-btn`);
    if (addButton) addButton.addEventListener("click", () => this.addItem());
  }

  async loadDeps() {
    for (const [key, url] of Object.entries(this.entity.deps)) {
      const data = await loadData(url);
      this.deps[key] = data.success ? data.data : [];
    }
  }

  async loadItems() {
    const data = await loadData(this.entity.apiList);
    this.items = (data && data.success && Array.isArray(data.data)) ? data.data : [];
  }

  async reloadAllDeps() {
    for (const manager of Object.values(managers)) {
      await manager.loadDeps();
    }
  }

  async reloadAll() {
    for (const manager of Object.values(managers)) {
      await manager.loadItems();
      await manager.loadDeps();
      manager.render();
    }
  }

  hasTabs() {
    return this.entity.tabs && this.entity.tabs.length > 0;
  }

  getFields() {
    if (this.hasTabs()) {
      return this.entity.tabs[0].fields;
    }
    return this.entity.fields || [];
  }

  async render() {
    this.container.innerHTML = "";

    if (Object.keys(this.entity.deps).length > 0 && this.isDepEmpty()) {
      this.container.innerHTML = `<div class="alert alert-warning">Please add a ${Object.keys(this.entity.deps)[0]} first.</div>`;
      return;
    }

    // Use async rendering for all entities with tabs
    if (this.hasTabs()) {
      this.renderWithAsyncTabs();
      return;
    }

    for (const item of this.items) {
      const el = await this.createElement(item, this.items.indexOf(item));
      this.container.appendChild(el);
    }

    if (this.items.length === 0) {
      this.container.innerHTML += '<div class="text-muted">No items configured.</div>';
    }
  }

  async renderWithAsyncTabs() {
    const challenges = await RequirementsWidget.loadChallenges();

    for (let i = 0; i < this.items.length; i++) {
      const item = this.items[i];
      const element = await this.createElementWithTabs(document.createElement("div"), item, i);
      this.container.appendChild(element);
    }

    if (this.items.length === 0) {
      this.container.innerHTML += '<div class="text-muted">No items configured.</div>';
    }
  }

  isDepEmpty() {
    return Object.values(this.deps).every((array) => array.length === 0);
  }

  async createElement(item, index) {
    const element = document.createElement("div");
    element.className = "border-bottom pb-3 mb-3";
    element.dataset.itemIndex = index;

    let html = `
      <div class="d-flex justify-content-between align-items-center mb-3">
        <h6>${this.entity.name} ${index + 1}</h6>
        <button type="button" class="close" data-action="delete"><span>&times;</span></button>
      </div>
      <div class="row">
    `;

    const fields = this.getFields();
    for (const field of fields) {
      html += await this.renderFieldHtml(field, this.getFieldValue(item, field.name));
    }

    html += `</div><div class="d-flex justify-content-end"><button class="btn btn-sm btn-success" data-action="save">Save</button></div>`;
    element.innerHTML = html;

    element.querySelector("[data-action='save']").addEventListener("click", () => this.handleSave(element, item));
    element.querySelector("[data-action='delete']").addEventListener("click", () => this.handleDelete(element, item));

    return element;
  }

  async createElementWithTabs(element, item, index) {
    element.className = "border-bottom pb-3 mb-3";
    element.dataset.itemIndex = index;

    const tabs = this.entity.tabs;
    const isNew = !item.id;
    const challenges = isNew ? [] : await RequirementsWidget.loadChallenges();
    const widgetContext = { deps: this.deps, item, challenges };

    let tabHeaders = `<ul class="nav nav-tabs" role="tablist">`;
    for (const tab of tabs) {
      const tabIndex = tabs.indexOf(tab);
      tabHeaders += `
        <li class="nav-item">
          <a class="nav-link ${tabIndex === 0 ? "active" : ""}" href="#${this.entityKey}-tab-${index}-${tabIndex}" data-toggle="tab">${tab.name}</a>
        </li>`;
    }
    tabHeaders += `</ul>`;

    let tabContent = `<div class="tab-content border border-top-0 p-3">`;
    for (const tab of tabs) {
      const tabIndex = tabs.indexOf(tab);
      tabContent += `<div class="tab-pane ${tabIndex === 0 ? "active" : ""}" id="${this.entityKey}-tab-${index}-${tabIndex}">`;
      tabContent += `<div class="row">`;

      for (const field of tab.fields) {
        const widget = await FieldWidgets.get(field.type);
        const value = this.getFieldValue(item, field.name);
        const widgetHtml = await widget.render(field, value, widgetContext);
        
        tabContent += `<div class="col-md-${field.type === "textarea" ? "12" : "6"}">`;
        tabContent += `<div class="form-group">`;
        tabContent += `<label>${field.label}</label>`;
        tabContent += widgetHtml;
        if (field.helpText) {
          tabContent += `<small class="form-text text-muted">${escapeHtml(field.helpText)}</small>`;
        }
        tabContent += `</div></div>`;
      }

      tabContent += `</div></div>`;
    }
    tabContent += `</div>`;

    let html = `
      <div class="d-flex justify-content-between align-items-center mb-3">
        <h6>${this.entity.name} ${index + 1}</h6>
        <button type="button" class="close" data-action="delete"><span>&times;</span></button>
      </div>
      ${tabHeaders}
      ${tabContent}
      <div class="d-flex justify-content-end mt-3">
        <button class="btn btn-sm btn-success" data-action="save">Save</button>
      </div>
    `;

    element.innerHTML = html;

    element.querySelector("[data-action='save']").addEventListener("click", () => this.handleSaveWithTabs(element, item, challenges));
    element.querySelector("[data-action='delete']").addEventListener("click", () => this.handleDelete(element, item));

    return element;
  }

  async renderFieldHtml(field, value) {
    const widget = await FieldWidgets.get(field.type);
    const widgetHtml = await widget.render(field, value, { deps: this.deps, item: {} });
    
    let html = `<div class="col-md-${field.type === "textarea" ? "12" : "6"}">`;
    html += `<div class="form-group">`;
    html += `<label>${field.label}</label>`;
    html += widgetHtml;
    if (field.helpText) {
      html += `<small class="form-text text-muted">${escapeHtml(field.helpText)}</small>`;
    }
    html += `</div></div>`;
    return html;
  }

  handleSaveWithTabs(div, item, challenges) {
    const data = this.getFormData(div);
    if (!data) return;

    for (const tab of this.entity.tabs) {
      for (const field of tab.fields) {
        if (field.type === "requirements") {
          const checkboxes = div.querySelectorAll(".requirements-checkbox:checked");
          const prerequisites = Array.from(checkboxes).map((cb) => parseInt(cb.value));
          data.requirements = prerequisites.length > 0 ? { prerequisites } : null;
        }
      }
    }

    this.handleSave(div, item, data);
  }

  getFieldValue(item, fieldName) {
    return item[fieldName];
  }

  getFormData(div) {
    const data = {};
    const fields = this.hasTabs() ? this.entity.tabs.flatMap((tab) => tab.fields) : this.getFields();

    for (const field of fields) {
      if (field.type === "requirements" || field.type === "avatar") continue;

      const element = div.querySelector(`[name="${field.name}"]`);
      if (!element) continue;

      if (field.maxLength && element.value.length > field.maxLength) {
        showToast("Error", `${field.label} exceeds maximum length of ${field.maxLength} characters`, "error");
        return null;
      }

      if (field.isJson) {
        data[field.name] = element.value.trim() ? JSON.parse(element.value) : null;
      } else {
        data[field.name] = element.value || null;
      }
    }
    return data;
  }

  async handleSave(div, item, overrideData = null) {
    const data = overrideData || this.getFormData(div);
    if (!data) return;
    
    const isNew = !item.id;
    const url = isNew ? this.entity.apiList : this.entity.apiDetail(item.id);
    const method = isNew ? "POST" : "PATCH";

    const button = div.querySelector("[data-action='save']");
    button.disabled = true;
    button.textContent = "Saving...";

    const fields = this.hasTabs() ? this.entity.tabs.flatMap((tab) => tab.fields) : this.getFields();
    const avatarField = fields.find((f) => f.type === "avatar");
    const avatarFieldName = avatarField?.name || "avatar";

    const avatarInput = div.querySelector(`[name="avatar"]`);
    const avatarFile = avatarInput?.files[0];

    try {
      if (Object.keys(data).length > 0 || isNew) {
        const result = await saveData(url, method, data);
        if (!result.success) {
          showToast("Error", result.errors ? JSON.stringify(result.errors) : (result.message || "Failed"), "error");
          return;
        }
        item = result.data;
      }

      if (avatarFile && item.id && this.entity.extraActions?.upload) {
        const uploadUrl = this.entity.extraActions.upload(item.id);
        const uploadResult = await uploadFile(uploadUrl, avatarFile, "avatar");
        if (!uploadResult.success) {
          showToast("Error", uploadResult.message || "Failed to upload file", "error");
          return;
        }
        if (uploadResult.data.avatar_location) {
          item.avatar_location = uploadResult.data.avatar_location;
        }
      }

      showToast("Success", isNew ? `${this.entity.name} created!` : `${this.entity.name} updated!`);
      await this.reloadAll();
    } catch (e) {
      showToast("Error", "Failed to save", "error");
    } finally {
      button.disabled = false;
      button.textContent = "Save";
    }
  }

  async handleDelete(div, item) {
    if (!confirm(`Delete this ${this.entity.name.toLowerCase()}?`)) return;
    if (!item.id) { div.remove(); return; }

    const button = div.querySelector("[data-action='delete']");
    button.disabled = true;

    try {
      const result = await deleteData(this.entity.apiDetail(item.id));
      if (result.success) {
        showToast("Success", `${this.entity.name} deleted!`);
        await this.reloadAll();
      } else {
        showToast("Error", result.message || "Failed", "error");
      }
    } catch (e) {
      showToast("Error", "Failed to delete", "error");
    } finally {
      button.disabled = false;
    }
  }

  async addItem() {
    const newItem = { id: null };
    if (this.hasTabs()) {
      this.createElementWithTabs(document.createElement("div"), newItem, this.items.length).then((element) => {
        this.container.appendChild(element);
      });
    } else {
      const element = await this.createElement(newItem, this.items.length);
      this.container.appendChild(element);
    }
  }
}


// ============================================================
// Initialize
// ============================================================

document.addEventListener("DOMContentLoaded", () => {
  new EntityManager("provider").init();
  new EntityManager("model").init();
  new EntityManager("contact").init();
});
