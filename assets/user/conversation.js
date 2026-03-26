function renderMarkdown(text) {
    if (!text) return "";

    const rawHtml = marked.parse(text);
    return DOMPurify.sanitize(rawHtml);
}

class ConversationManager {
    constructor() {
        // members
        this.conversation = document.getElementById("plugin-conversation");
        this.inputContent = document.getElementById("plugin-input-content");
        this.inputSend = document.getElementById("plugin-input-send");
        this.inputReset = document.getElementById("plugin-input-reset");
        this.conversationId = this.conversation?.dataset?.conversationId;

        // validators
        if (!this.conversationId)
            throw new Error("No conversation ID found");

        // listeners
        this.inputSend.addEventListener("click", () => this.sendMessage());
        this.inputReset.addEventListener("click", () => this.resetConversation());

        this.inputContent.addEventListener("keydown", (e) => {
            if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
    }

    async sendMessage() {
        const content = this.inputContent.value.trim();

        // validate the content
        if (!content) {
            showToast("Error", "Please enter a message", "error");
            return;
        }

        if (content.length > 4096) {
            showToast("Error", "Message exceeds maximum length of 4096 characters", "error");
            return;
        }

        // disable the actions
        this.inputSend.disabled = true;
        this.inputContent.disabled = true;

        // call the API
        try {
            const response = await CTFd.fetch(
                `/chat/api/conversation/${this.conversationId}/send`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({ content: content }),
                }
            );

            if (!response.ok)
                throw new Error("Could not contact the API.");

            await this.addMessage("USER", content);
            this.inputContent.value = "";

            await this.addMessageStreaming("ASSISTANT", response);

        } catch (error) {
            console.error(error);
            showToast(error.name || "Error", error.message || "Failed to send message", "error");
        } finally {
            this.inputSend.disabled = false;
            this.inputContent.disabled = false;
            this.inputContent.focus();
        }
    }

    async resetConversation() {
        // disable the action
        this.inputReset.disabled = true;

        // call the API
        try {
            const response = await CTFd.fetch(
                `/chat/api/conversation/${this.conversationId}/reset`,
                {
                    method: "POST",
                }
            );

            if (!response.ok)
                throw new Error("Could not contact the API.");

            this.clearConversation();
            showToast("Success", "Conversation cleared", "success");

        } catch (error) {
            console.error(error);
            showToast(error.name || "Error", error.message || "Failed to reset", "error");
        } finally {
            this.inputReset.disabled = false;
        }
    }

    async addMessage(role, content) {
        const messageElement = this.createMessageElement(role);
        const contentElement = document.createElement("div");

        // clean thinking tags
        if (role === "ASSISTANT")
            content = content.replace(/\[THINKING]|\[\/THINKING]/g, "");

        contentElement.innerHTML = renderMarkdown(content);
        
        messageElement.appendChild(contentElement);
        this.conversation.appendChild(messageElement);
        this.scrollToBottom();
    }

    async addMessageStreaming(role, response) {
        const messageElement = this.createMessageElement(role);
        const contentElement = document.createElement("span");
        messageElement.appendChild(contentElement);

        this.conversation.appendChild(messageElement);
        this.scrollToBottom();

        // prepare for reading
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        let isThinking = false;

        try {
            while (true) {
                // get the next token
                const { value, done } = await reader.read();
                if (done) break;

                // decode the token
                buffer += decoder.decode(value, { stream: true });

                // check for thinking tags
                if (buffer.includes("[/THINKING]")) {
                    isThinking = false;
                    buffer = buffer.replace(/\[\/THINKING\]/g, "");
                }
                
                if (buffer.includes("[THINKING]")) {
                    isThinking = true;
                    buffer = buffer.replace(/\[THINKING\]/g, "");
                }

                // update the content
                if (!isThinking && buffer)
                    contentElement.innerHTML = renderMarkdown(buffer);

                this.scrollToBottom();
            }
                // get the next token
        } finally {
            reader.releaseLock();
        }
    }

    createMessageElement(role) {
        const message = document.createElement("div");

        switch (role) {
            case "USER":
                message.className = "plugin-message plugin-message-user";
                break;
            case "ASSISTANT":
                message.className = "plugin-message plugin-message-assistant";
                break;
            default:
                throw new Error("Unknown role: " + role);
        }

        return message;
    }

    clearConversation() {
        this.conversation.innerHTML = "";
    }

    scrollToBottom() {
        this.conversation.scrollTop = this.conversation.scrollHeight;
    }
}

document.addEventListener("DOMContentLoaded", () => {
    new ConversationManager();
});
