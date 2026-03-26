// Entity Configurations

const ENTITIES = {
  provider: {
    name: "Provider",
    apiList: "/chat/api/admin/providers",
    apiDetail: (id) => `/chat/api/admin/providers/${id}`,
    deps: {},
    tabs: [
      {
        name: "Details",
        fields: [
          { name: "name", label: "Name", type: "text", placeholder: "Ollama", maxLength: 64 },
          { name: "type", label: "Type", type: "select", options: [{ value: 0, label: "Dummy" }, { value: 1, label: "Ollama" }] },
          { name: "base_url", label: "Base URL", type: "text", placeholder: "http://localhost:11434", maxLength: 128 },
          { name: "token", label: "Token", type: "text", placeholder: "Optional API token", maxLength: 128 },
        ],
      },
    ],
  },
  model: {
    name: "Model",
    apiList: "/chat/api/admin/models",
    apiDetail: (id) => `/chat/api/admin/models/${id}`,
    deps: { providers: "/chat/api/admin/providers" },
    tabs: [
      {
        name: "Details",
        fields: [
          { name: "name", label: "Name", type: "text", placeholder: "llama2, mistral", maxLength: 64 },
          { name: "provider_id", label: "Provider", type: "select" },
          { name: "think", label: "Enable Thinking", type: "select", options: [{ value: false, label: "No" }, { value: true, label: "Yes" }], helpText: "Enable the model to show its thinking process (Ollama models only)" },
        ],
      },
    ],
  },
  contact: {
    name: "Contact",
    apiList: "/chat/api/admin/contacts",
    apiDetail: (id) => `/chat/api/admin/contacts/${id}`,
    deps: { models: "/chat/api/admin/models" },
    extraActions: {
      upload: (id) => `/chat/api/admin/contacts/${id}/avatar`,
    },
    tabs: [
      {
        name: "Details",
        fields: [
          { name: "name", label: "Name", type: "text", placeholder: "AI Assistant", maxLength: 64 },
          { name: "model_id", label: "Model", type: "select" },
          { name: "description", label: "Description", type: "text", placeholder: "Brief description", maxLength: 256 },
          { name: "system_prompt", label: "System Prompt", type: "textarea", rows: 3, placeholder: "Instructions for the AI...", maxLength: 4096, helpText: "Jinja2 template. Available variables: user, solves (list of solved challenge IDs)" },
          { name: "avatar", label: "Avatar", type: "avatar" },
        ],
      },
      {
        name: "Requirements",
        fields: [
          { name: "requirements", label: "Requirements", type: "requirements" },
        ],
      },
    ],
  },
};
