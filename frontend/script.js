// ============================================================
// KISAN AI AGROCARE
// FRONTEND JAVASCRIPT
// ============================================================

let agroTypingElement = null;


// ============================================================
// INITIALIZATION
// ============================================================

window.addEventListener("load", function () {

    console.log("ðŸŒ¾ Kisan AI script.js loaded successfully.");

    createParticles();

});


// ============================================================
// PARTICLES
// ============================================================

function createParticles() {

    const particlesContainer =
        document.getElementById("particles");

    if (!particlesContainer) {
        return;
    }

    for (let i = 0; i < 20; i++) {

        const particle = document.createElement("div");

        particle.className = "particle";

        const size = Math.random() * 10 + 5;

        particle.style.width = `${size}px`;
        particle.style.height = `${size}px`;

        particle.style.left = `${Math.random() * 100}%`;
        particle.style.top = `${Math.random() * 100}%`;

        particle.style.animationDelay =
            `-${Math.random() * 15}s`;

        particle.style.opacity =
            `${Math.random() * 0.5 + 0.1}`;

        particlesContainer.appendChild(particle);
    }
}


// ============================================================
// QUICK QUESTION
// ============================================================

function setQuestion(question) {

    const input = document.getElementById("userInput");

    if (!input) {
        return;
    }

    input.value = question;

    input.focus();

    switchTab("doctor");
}


// ============================================================
// OPEN IMAGE UPLOAD
// ============================================================

function openImageUpload() {

    const imageInput =
        document.getElementById("imageInput");

    if (!imageInput) {
        return;
    }

    switchTab("doctor");

    setTimeout(function () {
        imageInput.click();
    }, 400);
}


// ============================================================
// TAB NAVIGATION
// ============================================================

function switchTab(tab) {

    let target = null;

    if (tab === "doctor") {
        target = document.getElementById("doctorSection");
    }

    if (tab === "advisor") {
        target = document.getElementById("advisorSection");
    }

    if (!target) {
        console.warn("Target section not found:", tab);
        return;
    }

    target.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });
}


// ============================================================
// FARMING GUIDE
// ============================================================

function showFarmingGuide() {

    const message =
        "ðŸŒ¾ Farming Guide: Ask Kisan AI about crop cultivation, fertilizers, pests, diseases, irrigation, soil management, or seasonal farming practices.";

    addMessage(message, "bot");

    switchTab("doctor");
}


// ============================================================
// GET SELECTED LANGUAGE
// ============================================================

function getSelectedLanguage() {

    const languageSelect =
        document.getElementById("languageSelect");

    if (!languageSelect) {
        return "en-IN";
    }

    return languageSelect.value || "en-IN";
}


// ============================================================
// IMAGE PREVIEW
// ============================================================

document.addEventListener("DOMContentLoaded", function () {

    const imageInput =
        document.getElementById("imageInput");

    const imagePreview =
        document.getElementById("imagePreview");

    const previewImg =
        document.getElementById("previewImg");


    if (!imageInput) {
        return;
    }


    imageInput.addEventListener("change", function () {

        const selectedFile =
            this.files && this.files.length > 0
                ? this.files[0]
                : null;


        if (!selectedFile) {
            return;
        }


                // Image type: check MIME type and file extension

        const allowedImageExtensions =
            /\.(jpg|jpeg|png|webp|gif|bmp)$/i;

        const hasValidImageType =
            selectedFile.type.startsWith("image/") ||
            allowedImageExtensions.test(selectedFile.name);

        if (!hasValidImageType) {

            alert("Please select a valid image file.");

            this.value = "";

            return;
        }


        // File size

        const maxSize =
            10 * 1024 * 1024;


        if (selectedFile.size > maxSize) {

            alert(
                "Image size should be less than 10 MB."
            );

            this.value = "";

            return;
        }


        // Preview

        const reader =
            new FileReader();


        reader.onload = function (event) {

            if (previewImg) {
                previewImg.src =
                    event.target.result;
            }

            if (imagePreview) {
                imagePreview.classList.remove("hidden");
            }
        };


        reader.onerror = function () {

            console.error(
                "Unable to read image."
            );

            alert(
                "Unable to preview this image."
            );
        };


        reader.readAsDataURL(selectedFile);

    });

});


// ============================================================
// CLEAR IMAGE
// ============================================================

function clearImage() {

    const imageInput =
        document.getElementById("imageInput");

    const imagePreview =
        document.getElementById("imagePreview");

    const previewImg =
        document.getElementById("previewImg");


    if (imageInput) {
        imageInput.value = "";
    }


    if (imagePreview) {
        imagePreview.classList.add("hidden");
    }


    if (previewImg) {
        previewImg.src = "";
    }
}


// ============================================================
// ADD MESSAGE
// ============================================================

function addMessage(
    text,
    sender,
    imageSrc = null,
    evidence = [],
    translationContext = null,
    confidence = ""
) {

    const chatBox =
        document.getElementById("chatBox");


    if (!chatBox) {

        console.error(
            "âŒ chatBox element not found."
        );

        return;
    }


    const messageWrapper =
        document.createElement("div");


    messageWrapper.classList.add(
        "chat-message",
        "flex",
        "gap-3",
        "mb-4"
    );


    if (sender === "user") {

        messageWrapper.classList.add(
            "justify-end"
        );
    }


    const messageBubble =
        document.createElement("div");


    if (sender === "user") {

        messageBubble.className =
            "bg-green-600 text-white p-4 rounded-2xl rounded-tr-none max-w-xl shadow-sm";

    } else {

        messageBubble.className =
            "bg-white text-gray-800 p-4 rounded-2xl rounded-tl-none shadow-md max-w-xl";
    }


    // Image

    if (imageSrc) {

        const messageImage =
            document.createElement("img");

        messageImage.src = imageSrc;

        messageImage.className =
            "max-w-xs rounded-lg mb-3";

        messageImage.alt =
            "Uploaded crop image";

        messageBubble.appendChild(
            messageImage
        );
    }


    // Text

    if (text) {

        const messageText =
            document.createElement("div");

        messageText.innerHTML = renderMarkdown(text);

        messageText.style.whiteSpace =
            "pre-wrap";

        messageText.classList.add(
            "leading-7"
        );

        messageBubble.appendChild(
            messageText
        );
    }

    if (sender === "bot" && confidence) {
        const status = document.createElement("p");
        status.className = "mt-3 text-xs font-medium text-gray-500";
        const labels = {
            sufficient_evidence: "Answer grounded in verified source passages.",
            insufficient_evidence: "No sufficient verified evidence was found; the assistant abstained.",
            answer_generation_unavailable: "",
            answer_validation_failed: "The answer was withheld because its quantities did not match the source.",
            citation_validation_failed: "The answer was withheld because it lacked valid source citations.",
        };
        status.textContent = labels[confidence] || "Evidence status: " + confidence;
        messageBubble.appendChild(status);
    }

    if (sender === "bot" && Array.isArray(evidence) && evidence.length > 0) {
        const sourceList = document.createElement("section");
        sourceList.className = "mt-4 border-t border-gray-200 pt-3";
        const heading = document.createElement("h4");
        heading.className = "text-xs font-bold uppercase tracking-wide text-green-800";
        heading.textContent = "Evidence sources";
        sourceList.appendChild(heading);

        evidence.forEach(source => {
            const item = document.createElement("article");
            item.className = "mt-3 rounded-xl bg-green-50 p-3 text-xs leading-5 text-gray-700";
            const title = document.createElement("p");
            title.className = "font-semibold text-gray-900";
            const citationDetails = [
                source.reference,
                source.source_title,
                source.author,
                source.publisher,
                source.publication_year,
                source.page ? `p. ${source.page}` : "",
            ].filter(Boolean);
            const uniqueCitationDetails = citationDetails.filter((value, index, values) =>
                values.findIndex(item =>
                    item.trim().replace(/\s+/g, " ").toLowerCase() ===
                    value.trim().replace(/\s+/g, " ").toLowerCase()
                ) === index
            );
            title.textContent = uniqueCitationDetails.join(" \u00B7 ");
            item.appendChild(title);

            if (source.excerpt) {
                const excerpt = document.createElement("p");
                excerpt.className = "mt-1 whitespace-pre-wrap";
                excerpt.textContent = source.excerpt;
                item.appendChild(excerpt);
            }
            if (source.source_url) {
                try {
                    const sourceUrl = new URL(source.source_url);
                    if (sourceUrl.protocol === "http:" || sourceUrl.protocol === "https:") {
                        const link = document.createElement("a");
                        link.className = "mt-1 inline-block break-all text-green-800 underline";
                        link.href = sourceUrl.href;
                        link.target = "_blank";
                        link.rel = "noopener noreferrer";
                        link.textContent = sourceUrl.href;
                        item.appendChild(link);
                    }
                } catch (error) {
                    console.warn("Ignoring invalid evidence source URL:", error);
                }
            }
            sourceList.appendChild(item);
        });
        messageBubble.appendChild(sourceList);

        if (translationContext) {
            const translationControls = document.createElement("div");
            translationControls.className = "mt-4 flex flex-col items-start gap-3";
            const controlLabel = document.createElement("span");
            controlLabel.className = "text-sm font-semibold text-gray-700";
            controlLabel.textContent = "Translate grounded answer:";
            translationControls.appendChild(controlLabel);

            [
                ["en-IN", "English"],
                ["kn-IN", "\u0C95\u0CA8\u0CCD\u0CA8\u0CA1"],
                ["te-IN", "\u0C24\u0C46\u0C32\u0C41\u0C17\u0C41"],
            ].forEach(([language, label]) => {
                const button = document.createElement("button");
                button.type = "button";
                button.className = "rounded-lg border border-green-200 px-2 py-1 text-xs font-medium text-green-800 hover:bg-green-50";
                button.textContent = label;
                button.addEventListener("click", () => {
                    translateGroundedAnswer(
                        button,
                        language,
                        translationContext,
                        translationPanel
                    );
                });
                translationControls.appendChild(button);
            });
            messageBubble.appendChild(translationControls);

            const translationPanel = document.createElement("div");
            translationPanel.className = "mt-3 hidden rounded-xl border border-blue-100 bg-blue-50 p-3";
            messageBubble.appendChild(translationPanel);
        }
    }


    messageWrapper.appendChild(
        messageBubble
    );

    chatBox.appendChild(
        messageWrapper
    );


    chatBox.scrollTop =
        chatBox.scrollHeight;
}


async function translateGroundedAnswer(button, language, context, panel) {
    const buttons = button.parentElement.querySelectorAll("button");
    buttons.forEach(item => {
        item.disabled = true;
    });
    panel.classList.remove("hidden");
    panel.textContent = "Retrieving the same verified evidence and preparing the answer in the selected language...";

    try {
        const formData = new FormData();
        formData.append("question", context.question || "");
        formData.append("original_answer", context.originalAnswer || "");
        formData.append("language", language);
        if (context.imageFile) {
            formData.append("image", context.imageFile);
        }
        const response = await fetch("/translate", {
            method: "POST",
            body: formData,
        });
        const result = await response.json();
        if (response.status === 401) {
            window.location.href = "/login";
            return;
        }
        if (response.status === 401) {
            window.location.href = "/login";
            return;
        }

        if (!response.ok) {
            throw new Error(result.error || "The answer could not be translated.");
        }

        panel.replaceChildren();
        const answer = document.createElement("div");
        answer.className = "text-sm leading-6 text-gray-800";
        answer.innerHTML = renderMarkdown(result.answer || result.reply || "");
        panel.appendChild(answer);

        if (Array.isArray(result.evidence) && result.evidence.length > 0) {
            const sources = document.createElement("p");
            sources.className = "mt-2 text-xs text-gray-600";
            sources.textContent = "Verified sources: " + result.evidence.map(item => {
                const details = [
                    item.reference,
                    item.source_title,
                    item.author,
                    item.publication_year,
                    item.page ? `p. ${item.page}` : "",
                ].filter(Boolean);
                return details.join(" \u00B7 ");
            }).join(" | ");
            panel.appendChild(sources);
        }
    } catch (error) {
        console.error("Grounded answer translation failed:", error);
        panel.textContent = error.message;
    } finally {
        buttons.forEach(item => {
            item.disabled = false;
        });
    }
}


// ============================================================
// TYPING INDICATOR
// ============================================================

function showTyping() {

    const chatBox =
        document.getElementById("chatBox");


    if (!chatBox) {
        return;
    }


    if (agroTypingElement) {
        return;
    }


    agroTypingElement =
        document.createElement("div");


    agroTypingElement.className =
        "bg-white rounded-2xl rounded-tl-none shadow-md mb-4 w-fit";


    agroTypingElement.innerHTML = `
        <div class="typing-indicator">
            <span></span>
            <span></span>
            <span></span>

            <span class="ml-2 text-sm text-gray-500">
                Kisan AI AgroCare is analyzing...
            </span>
        </div>
    `;


    chatBox.appendChild(
        agroTypingElement
    );


    chatBox.scrollTop =
        chatBox.scrollHeight;
}


// ============================================================
// HIDE TYPING
// ============================================================

function hideTyping() {

    if (agroTypingElement) {

        agroTypingElement.remove();

        agroTypingElement = null;
    }
}


// ============================================================
// SEND MESSAGE
// ============================================================

async function sendMessage() {

    console.log(
        "âœ… sendMessage() called"
    );


    const currentInput =
        document.getElementById("userInput");

    const currentImageInput =
        document.getElementById("imageInput");

    const currentPreviewImg =
        document.getElementById("previewImg");


    if (!currentInput) {

        console.error(
            "âŒ userInput not found."
        );

        return;
    }


    const message =
        currentInput.value.trim();


    let selectedFile = null;


    if (
        currentImageInput &&
        currentImageInput.files &&
        currentImageInput.files.length > 0
    ) {

        selectedFile =
            currentImageInput.files[0];
    }


    // Validation

    if (!message && !selectedFile) {

        alert(
            "Please type a question or select a crop image."
        );

        return;
    }


    // Image preview

    let imageSource = null;


    if (
        selectedFile &&
        currentPreviewImg
    ) {

        imageSource =
            currentPreviewImg.src;
    }


    // Add user message

    addMessage(
        message ||
        "ðŸŒ¿ Crop image uploaded for diagnosis.",
        "user",
        imageSource
    );


    showTyping();


    // Disable send button

    const sendButton =
        document.getElementById("sendBtn");


    if (sendButton) {

        sendButton.disabled = true;

        sendButton.style.opacity = "0.6";

        sendButton.style.cursor =
            "not-allowed";
    }


    try {

        const formData =
            new FormData();


        formData.append(
            "message",
            message
        );

        formData.append(
            "language",
            getSelectedLanguage()
        );


        if (selectedFile) {

            console.log(
                "ðŸ“· Sending image:",
                selectedFile.name
            );

            formData.append(
                "image",
                selectedFile
            );
        }


        console.log(
            "ðŸ“¡ Sending POST /chat..."
        );


        const response =
            await fetch(
                "/chat",
                {
                    method: "POST",
                    body: formData
                }
            );


        console.log(
            "ðŸ“¥ Response status:",
            response.status
        );


        if (response.status === 401) {
            window.location.href = "/login";
            return;
        }

        if (!response.ok) {

            throw new Error(
                `Server returned HTTP ${response.status}`
            );
        }


        const data =
            await response.json();


        console.log(
            "ðŸ¤– AI response:",
            data
        );


        hideTyping();


        if (data.answer || data.reply) {

            addMessage(
                data.answer || data.reply,
                "bot",
                null,
                data.evidence || [],
                {
                    question: message,
                    imageFile: selectedFile,
                    originalAnswer: data.answer || data.reply || "",
                },
                data.confidence || ""
            );


        } else if (data.error) {

            const errorMessage =
                "âš ï¸ " + data.error;

            addMessage(
                errorMessage,
                "bot"
            );


        } else {

            const emptyMessage =
                "AI returned an empty response.";

            addMessage(
                "âš ï¸ " + emptyMessage,
                "bot"
            );


        }


        // Clear

        currentInput.value = "";

        clearImage();


    } catch (error) {

        console.error(
            "âŒ Chat Error:",
            error
        );


        hideTyping();


        const errorMessage =
            "âš ï¸ Unable to connect to Kisan AI AgroCare. Please check the backend and try again.";


        addMessage(
            errorMessage,
            "bot"
        );


    } finally {

        if (sendButton) {

            sendButton.disabled = false;

            sendButton.style.opacity = "1";

            sendButton.style.cursor =
                "pointer";
        }
    }
}


// ============================================================
// CROP RECOMMENDATION
// ============================================================

async function getRecommendation() {

    const soilElement =
        document.getElementById("soilInput");

    const seasonElement =
        document.querySelector(
            'input[name="season"]:checked'
        );

    const resultElement =
        document.getElementById("advisorResult");

    const resultsContainer =
        document.getElementById("resultsContainer");


    if (!soilElement || !seasonElement) {

        alert(
            "Please select both Soil Type and Season!"
        );

        return;
    }


    const soil =
        soilElement.value;

    const season =
        seasonElement.value;


    if (!soil || !season) {

        alert(
            "Please select both Soil Type and Season!"
        );

        return;
    }


    if (resultElement) {

        resultElement.classList.add(
            "hidden"
        );
    }


    try {

        console.log(
            "ðŸŒ¾ Requesting crop recommendations..."
        );


        const response =
            await fetch(
                "/recommend",
                {
                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body: JSON.stringify({
                        soil: soil,
                        season: season,
                        language: getSelectedLanguage()
                    })
                }
            );

        const data = await response.json();

        if (response.status === 401) {
            window.location.href = "/login";
            return;
        }

        if (!response.ok) {
            throw new Error(data.error || `Server returned HTTP ${response.status}`);
        }


        console.log(
            "ðŸŒ± Recommendation response:",
            data
        );


        if (!resultsContainer) {
            return;
        }


        resultsContainer.replaceChildren();
        const card = document.createElement("article");
        card.className = "rounded-2xl border bg-white p-6 shadow-sm";
        const answer = document.createElement("p");
        answer.className = "whitespace-pre-wrap leading-7 text-gray-800";
        answer.textContent = data.answer || data.reply || "";
        card.appendChild(answer);

        const confidenceLabels = {
            sufficient_evidence: "Grounded in verified sources.",
            insufficient_evidence: "No sufficient verified evidence was found; guidance was withheld.",
            answer_generation_unavailable: "",
            answer_validation_failed: "Guidance was withheld because its quantities did not match the source.",
            citation_validation_failed: "Guidance was withheld because it lacked valid source citations.",
        };
        if (data.confidence) {
            const status = document.createElement("p");
            status.className = "mt-3 text-xs font-medium text-gray-500";
            status.textContent = confidenceLabels[data.confidence] || `Evidence status: ${data.confidence}`;
            card.appendChild(status);
        }

        const evidence = Array.isArray(data.evidence) ? data.evidence : [];
        if (evidence.length > 0) {
            const heading = document.createElement("h4");
            heading.className = "mt-5 font-semibold text-green-800";
            heading.textContent = "Verified sources";
            card.appendChild(heading);
            evidence.forEach(source => {
                const sourceItem = document.createElement("p");
                sourceItem.className = "mt-2 text-sm leading-6 text-gray-600";
                sourceItem.textContent = [
                    source.reference,
                    source.source_title,
                    source.author,
                    source.publication_year,
                    source.page ? `p. ${source.page}` : "",
                ].filter(Boolean).join(" \u00B7 ");
                card.appendChild(sourceItem);
            });
        }
        resultsContainer.appendChild(card);


        if (resultElement) {

            resultElement.classList.remove(
                "hidden"
            );
        }

    } catch (error) {

        console.error(
            "âŒ Recommendation Error:",
            error
        );

        if (resultsContainer) {
            resultsContainer.replaceChildren();
            const errorMessage = document.createElement("p");
            errorMessage.className = "rounded-2xl bg-red-50 p-4 text-red-700";
            errorMessage.textContent = error.message || "Crop guidance is unavailable.";
            resultsContainer.appendChild(errorMessage);
            if (resultElement) {
                resultElement.classList.remove("hidden");
            }
        }
    }
}


// ============================================================
// HTML ESCAPE
// ============================================================


function renderMarkdown(text) {
    let raw = String(text ?? "");

    // Normalize escaped newlines and actual Windows line endings.
    raw = raw.replace(/\\r\\n|\\n|\\r/g, "\n");
    raw = raw.replace(/\r\n?/g, "\n");

    // Protect escaped bullet prefixes before removing other Markdown escapes.
    raw = raw.replace(/^([ \t]*)\\([-*])(?=\s)/gm, "$1$2");

    // Remove Markdown escape characters before common formatting symbols.
    raw = raw.replace(/\\([\\`*_{}\[\]()#+.!|>~-])/g, "$1");

    // Handle backslash-newline separators from translated responses.
    raw = raw.replace(/\\[ \t]*\n/g, "\n");

    // Escape HTML before adding safe formatting tags.
    const escaped = escapeHtml(raw);
    const lines = escaped.split("\n");

    let html = "";
    let listType = "";

    function closeList() {
        if (listType) {
            html += `</${listType}>`;
            listType = "";
        }
    }

    function formatInline(value) {
        return value
            .replace(/\*\*\*(.+?)\*\*\*/g, "<strong><em>$1</em></strong>")
            .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
            .replace(/\*([^*\n]+)\*/g, "<em>$1</em>")
            .replace(/`([^`\n]+)`/g, "<code>$1</code>");
    }

    for (const originalLine of lines) {
        let line = originalLine.trim();

        if (!line) {
            closeList();
            continue;
        }

        // Recognize escaped, ordinary and mixed bullet markers.
        const bullet = line.match(/^(?:\\?[-*]|\*[-*])\s+(.+)$/);
        const numbered = line.match(/^\d+[.)]\s+(.+)$/);

        if (bullet || numbered) {
            const type = bullet ? "ul" : "ol";

            if (listType !== type) {
                closeList();
                html += type === "ul"
                    ? '<ul class="list-disc pl-6 my-2 space-y-1">'
                    : '<ol class="list-decimal pl-6 my-2 space-y-1">';
                listType = type;
            }

            html += `<li>${formatInline((bullet || numbered)[1])}</li>`;
            continue;
        }

        closeList();

        // Recognize bold section labels in any language.
        const boldLabel = line.match(/^\*{1,3}(.+?):\*{1,3}\s*(.*)$/);

        if (boldLabel) {
            html += `<p class="mt-3 mb-1"><strong>${formatInline(boldLabel[1])}:</strong>${boldLabel[2] ? " " + formatInline(boldLabel[2]) : ""}</p>`;
            continue;
        }

        // Recognize ordinary Markdown headings.
        const heading = line.match(/^#{1,3}\s+(.+)$/);

        if (heading) {
            html += `<h3 class="mt-3 mb-2 font-bold">${formatInline(heading[1])}</h3>`;
            continue;
        }

        // Recognize common English section labels.
        const label = line.match(/^(Crop|Problem|Observed Symptoms|Possible Causes|Management|Prevention|Evidence|Verified sources):\s*(.*)$/i);

        if (label) {
            html += `<p class="mt-3 mb-1"><strong>${formatInline(label[1])}:</strong>${label[2] ? " " + formatInline(label[2]) : ""}</p>`;
        } else {
            html += `<p class="mb-2">${formatInline(line)}</p>`;
        }
    }

    closeList();
    return html;
}

function escapeHtml(text) {

    const div =
        document.createElement("div");

    div.innerText = text;

    return div.innerHTML;
}


// ============================================================
// ENTER KEY
// ============================================================

document.addEventListener(
    "DOMContentLoaded",
    function () {

        const input =
            document.getElementById("userInput");


        if (!input) {
            return;
        }


        input.addEventListener(
            "keydown",
            function (event) {

                if (event.key === "Enter") {

                    event.preventDefault();

                    sendMessage();
                }
            }
        );

    }
);


// ============================================================
// LANGUAGE CHANGE
// ============================================================

document.addEventListener(
    "DOMContentLoaded",
    function () {

        const languageSelect =
            document.getElementById(
                "languageSelect"
            );


        if (!languageSelect) {
            return;
        }


        languageSelect.addEventListener(
            "change",
            function () {

                console.log(
                    "ðŸŒ Selected language:",
                    this.value
                );
            }
        );

    }
);


// ============================================================
// FINAL DEBUG
// ============================================================

console.log(
    "ðŸŒ¾ Kisan AI AgroCare JavaScript ready."
);










