// Field Widget Base Class
class FieldWidget {
  async render(field, value, context) {
    throw new Error("Not implemented");
  }
}


// Text Input Widget
class TextWidget extends FieldWidget {
  async render(field, value, context) {
    const maxLengthAttr = field.maxLength ? ` maxlength="${field.maxLength}"` : "";
    return `<input type="text" class="form-control" name="${field.name}" value="${escapeHtml(value || "")}" placeholder="${field.placeholder || ""}"${maxLengthAttr}>`;
  }
}


// Select Widget
class SelectWidget extends FieldWidget {
  async render(field, value, context) {
    let html = `<select class="custom-select" name="${field.name}">`;
    html += `<option value="">Select...</option>`;

    if (field.options) {
      for (const opt of field.options) {
        html += `<option value="${opt.value}" ${String(opt.value) === String(value) ? "selected" : ""}>${escapeHtml(opt.label)}</option>`;
      }
    } else {
      const depKey = field.name.replace("_id", "s");
      const depItems = context.deps[depKey] || [];
      for (const opt of depItems) {
        const label = opt.type !== undefined ? `${opt.name} (${opt.type})` : opt.name;
        html += `<option value="${opt.id}" ${String(opt.id) === String(value) ? "selected" : ""}>${escapeHtml(label)}</option>`;
      }
    }
    html += `</select>`;
    return html;
  }
}


// Textarea Widget
class TextareaWidget extends FieldWidget {
  async render(field, value, context) {
    const textValue = field.isJson && value ? JSON.stringify(value, null, 2) : (value || "");
    const maxLengthAttr = field.maxLength ? ` maxlength="${field.maxLength}"` : "";
    return `<textarea class="form-control" name="${field.name}" rows="${field.rows || 3}" placeholder="${field.placeholder || ""}"${maxLengthAttr}>${escapeHtml(textValue)}</textarea>`;
  }
}


// Avatar Widget
class AvatarWidget extends FieldWidget {
  async render(field, value, context) {
    const item = context.item;
    const currentAvatar = item.avatar_location || "";
    const avatarSrc = currentAvatar ? "/files/" + currentAvatar : "";
    let html = `<div class="d-flex align-items-center gap-3">`;
    if (avatarSrc) {
      html += `<img src="${escapeHtml(avatarSrc)}" alt="Avatar" style="width: 48px; height: 48px; object-fit: cover; border-radius: 50%;">`;
    }
    html += `<input type="file" name="avatar" accept="image/*" class="form-control-file">`;
    html += `</div>`;
    return html;
  }
}


// Requirements Widget
class RequirementsWidget extends FieldWidget {
  static challengesCache = null;

  static async loadChallenges() {
    if (RequirementsWidget.challengesCache) {
      return RequirementsWidget.challengesCache;
    }
    const response = await CTFd.fetch("/api/v1/challenges?view=admin", {
      method: "GET",
      credentials: "same-origin",
      headers: { Accept: "application/json" },
    });
    const data = await response.json();
    RequirementsWidget.challengesCache = data.success ? data.data : [];
    return RequirementsWidget.challengesCache;
  }

  async render(field, value, context) {
    const item = context.item;
    const challenges = await RequirementsWidget.loadChallenges();
    const requirements = item.requirements || {};
    const prerequisites = requirements.prerequisites || [];

    if (challenges.length === 0) {
      return `<div class="alert alert-info">Requirements are only available after saving.</div>`;
    }

    return `
      <small class="form-text text-muted d-block mb-2">
        Select challenges that users must solve to access this contact
      </small>
      <div class="border rounded p-2" style="max-height: 300px; overflow-y: auto;">
        ${challenges.map((ch) => `
          <div class="form-check">
            <input class="form-check-input requirements-checkbox" type="checkbox" value="${ch.id}" 
              ${prerequisites.includes(ch.id) ? "checked" : ""}>
            <label class="form-check-label">
              ${escapeHtml(ch.name)} (${escapeHtml(ch.category)})
            </label>
          </div>
        `).join("")}
      </div>
      <small class="form-text text-muted mt-2">
        Leave all unchecked to make contact visible to everyone
      </small>`;
  }
}


// Field Widget Registry
const FieldWidgets = {
  text: new TextWidget(),
  select: new SelectWidget(),
  textarea: new TextareaWidget(),
  avatar: new AvatarWidget(),
  requirements: new RequirementsWidget(),

  async get(type) {
    return FieldWidgets[type] || FieldWidgets.text;
  }
};
