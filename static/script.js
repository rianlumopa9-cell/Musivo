document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach((b) => {
            b.classList.remove("active");
            b.setAttribute("aria-selected", "false");
        });
        document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));

        btn.classList.add("active");
        btn.setAttribute("aria-selected", "true");
        document.getElementById("panel-" + btn.dataset.tab).classList.add("active");

        if (btn.dataset.tab === "playlist") renderPlaylist();
    });
});

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
}

function songIdentity(song) {
    const video = song.video !== undefined ? song.video : song;
    const judul = song.judul || (video && video.judul) || "";
    const artis = song.artis || (video && video.channel) || "";
    return { judul, artis };
}

function buatIndikatorLoading(teks) {
    const wrap = el("div", "empty-state loading-wrap");
    if (teks) wrap.appendChild(document.createTextNode(teks));

    const dots = el("span", "typing-dots");
    dots.appendChild(el("span"));
    dots.appendChild(el("span"));
    dots.appendChild(el("span"));
    wrap.appendChild(dots);

    return wrap;
}

async function togglePlaylist(song, onDone) {
    try {
        const res = await fetch("/playlist", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(song)
        });
        const data = await res.json();

        if (!res.ok) {
            console.error(data.error || "Gagal menyimpan ke playlist.");
            return;
        }

        if (onDone) onDone(data.tersimpan);
    } catch (error) {
        console.error("Gagal menghubungi server untuk playlist:", error);
    }
}

async function renderPlaylist() {
    const container = document.getElementById("playlist-result");
    container.innerHTML = "";
    container.appendChild(el("div", "empty-state", "Memuat playlist..."));

    try {
        const res = await fetch("/playlist");
        const data = await res.json();
        renderList(
            container,
            data,
            "📁 Playlist kamu masih kosong. Simpan lagu lewat tombol \"💾 Simpan\" di tab lain."
        );
    } catch (error) {
        container.innerHTML = "";
        container.appendChild(el("div", "error-state", "Gagal memuat playlist."));
        console.error(error);
    }
}

function songCard(song) {
    // song bisa berupa hasil rule-based lokal (punya .video, .mood, .skor)
    // atau hasil pencarian YouTube langsung (punya .channel/.url/.thumbnail).
    const video = song.video !== undefined ? song.video : song;
    const { judul, artis } = songIdentity(song);

    const card = el("div", "song-card");

    if (video && video.thumbnail) {
        const img = el("img", "song-thumbnail");
        img.src = video.thumbnail;
        img.alt = "";
        card.appendChild(img);
    } else {
        card.appendChild(el("div", "song-thumbnail placeholder", "🎵"));
    }

    const info = el("div", "song-info");
    info.appendChild(el("div", "song-title", judul || "Tanpa judul"));

    const metaBits = [];
    if (artis) metaBits.push(artis);
    if (song.genre) metaBits.push(song.genre);
    if (song.bahasa) metaBits.push(song.bahasa);
    if (metaBits.length) info.appendChild(el("div", "song-meta", metaBits.join(" • ")));

    const link = video && video.url
        ? video.url
        : "https://www.youtube.com/results?search_query=" +
          encodeURIComponent((judul || "") + " " + (artis || ""));

    const actions = el("div", "song-actions");

    const playBtn = el("a", "play-button", video && video.url ? "▶ Putar" : "🔎 Cari di YouTube");
    playBtn.href = link;
    playBtn.target = "_blank";
    playBtn.rel = "noopener noreferrer";
    actions.appendChild(playBtn);
    
    if (judul && artis) {

        const sukaBtn = el("button", "icon-btn", "👍 Suka");
        const skipBtn = el("button", "icon-btn", "👎 Skip");

        function setFeedbackUI(status) {
            sukaBtn.classList.toggle("active-suka", status === "suka");
            skipBtn.classList.toggle("active-skip", status === "skip");
        }
        setFeedbackUI(song.feedback || null);

        async function kirimFeedback(aksi) {
            sukaBtn.disabled = true;
            skipBtn.disabled = true;
            try {
                const res = await fetch("/feedback", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ judul, artis, aksi })
                });
                const data = await res.json();

                if (!res.ok) {
                    console.error(data.error || "Gagal mengirim feedback.");
                    return;
                }

                setFeedbackUI(data.feedback || null);

               if (data.feedback === "skip") {
                    card.remove();
                }
            } catch (error) {
                console.error("Gagal menghubungi server untuk feedback:", error);
            } finally {
                sukaBtn.disabled = false;
                skipBtn.disabled = false;
            }
        }

        sukaBtn.addEventListener("click", () => kirimFeedback("suka"));
        skipBtn.addEventListener("click", () => kirimFeedback("skip"));

        actions.appendChild(sukaBtn);
        actions.appendChild(skipBtn);

        const simpanBtn = el("button", "icon-btn");

        function setSimpanUI(tersimpan) {
            simpanBtn.textContent = tersimpan ? "✅ Tersimpan" : "💾 Simpan";
            simpanBtn.classList.toggle("active-simpan", tersimpan);
        }
        setSimpanUI(!!song.tersimpan);

        simpanBtn.addEventListener("click", () => {
            simpanBtn.disabled = true;
            togglePlaylist(
                {
                    judul,
                    artis,
                    genre: song.genre || null,
                    bahasa: song.bahasa || null,
                    video: video && video.url
                        ? { url: video.url, thumbnail: video.thumbnail || "" }
                        : null
                },
                (tersimpan) => {
                    setSimpanUI(tersimpan);
                    simpanBtn.disabled = false;

                    const panelPlaylist = document.getElementById("panel-playlist");
                    if (!tersimpan && panelPlaylist && panelPlaylist.classList.contains("active")) {
                        card.remove();
                    }
                }
            );
        });

        actions.appendChild(simpanBtn);
    }

    info.appendChild(actions);
    card.appendChild(info);
    return card;
}

function renderList(container, songs, emptyText) {
    container.innerHTML = "";

    if (!songs || songs.length === 0) {
        container.appendChild(el("div", "empty-state", emptyText));
        return;
    }

    const JEDA_ANTAR_KARTU_MS = 110;

    songs.forEach((s, index) => {
        const card = songCard(s);
        container.appendChild(card);

        setTimeout(() => {
            requestAnimationFrame(() => card.classList.add("visible"));
        }, index * JEDA_ANTAR_KARTU_MS);
    });
}

const chatBox = document.getElementById("chat-box");
const userInput = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");

function addBotMessage(nodeOrText) {
    const msg = el("div", "message bot");
    if (typeof nodeOrText === "string") {
        msg.textContent = nodeOrText;
    } else {
        msg.appendChild(nodeOrText);
    }
    chatBox.appendChild(msg);
    chatBox.scrollTop = chatBox.scrollHeight;
    return msg;
}

async function sendMessage() {
    const pesan = userInput.value.trim();
    if (!pesan) return;

    chatBox.appendChild(el("div", "message user", pesan));
    userInput.value = "";
    sendBtn.disabled = true;

    const loading = addBotMessage("🤖 Sedang mencari lagu yang cocok...");
    chatBox.scrollTop = chatBox.scrollHeight;

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: pesan })
        });

        const data = await response.json();
        loading.remove();

        if (!response.ok || data.error) {
            addBotMessage("❌ " + (data.error || "Terjadi kesalahan."));
            return;
        }

        if (data.metode === "tidak_terdeteksi") {
            addBotMessage(
                "🤖 Aku belum bisa menangkap mood atau aktivitasmu. Coba ceritakan lebih spesifik, " +
                'misalnya "aku semangat, mau olahraga".'
            );
            return;
        }

        const bits = [];
        if (data.mood_label) bits.push("mood " + data.mood_label);
        if (data.aktivitas_label) bits.push("aktivitas " + data.aktivitas_label);

        const summary = el("div");
        summary.appendChild(document.createTextNode("🤖 Aku menangkap " + bits.join(" dan ") + ". "));
        summary.appendChild(
            el(
                "span",
                "tag",
                data.metode === "rule_based_lokal" ? "Cocok di database" : "Pencarian umum"
            )
        );

        const lain = [...(data.mood_lain || []), ...(data.aktivitas_lain || [])];
        if (lain.length) {
            summary.appendChild(document.createElement("br"));
            summary.appendChild(
                el("span", "song-meta", "Terdeteksi juga: " + lain.join(", "))
            );
        }

        addBotMessage(summary);

        renderList(
            (() => {
                const wrap = el("div", "result-list");
                chatBox.appendChild(wrap);
                return wrap;
            })(),
            data.lagu,
            "😕 Belum menemukan lagu yang cocok."
        );

        chatBox.scrollTop = chatBox.scrollHeight;

    } catch (error) {
        loading.remove();
        addBotMessage("❌ Terjadi kesalahan saat menghubungi server.");
        console.error(error);
    } finally {
        sendBtn.disabled = false;
    }
}

sendBtn.addEventListener("click", sendMessage);
userInput.addEventListener("keypress", (e) => {
    if (e.key === "Enter") sendMessage();
});

function dukungSpeechRecognition() {
    return "SpeechRecognition" in window || "webkitSpeechRecognition" in window;
}

// Fungsi umum untuk memasang input suara ke tombol mic & kolom input mana pun.
//   tombol         : elemen tombol 🎤
//   inputEl        : kolom input yang mau diisi hasil suara
//   saatSelesai    : fungsi yang dipanggil setelah teks terisi (mis. kirim chat / cari lagu)
//   tampilkanError : fungsi untuk menampilkan pesan error di tab yang bersangkutan
function pasangMic(tombol, inputEl, saatSelesai, tampilkanError) {
    if (!tombol) return;

    if (!dukungSpeechRecognition()) {
        tombol.disabled = true;
        tombol.title = "Browser ini belum mendukung input suara. Coba pakai Google Chrome.";
        return;
    }

    const SpeechRecognitionCtor = window.SpeechRecognition || window.webkitSpeechRecognition;
    const recognition = new SpeechRecognitionCtor();

    recognition.lang = "id-ID";
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    let sedangMendengarkan = false;

    recognition.addEventListener("start", () => {
        sedangMendengarkan = true;
        tombol.classList.add("recording");
        tombol.textContent = "🔴";
        tombol.title = "Sedang mendengarkan... klik untuk berhenti.";
    });

    recognition.addEventListener("end", () => {
        sedangMendengarkan = false;
        tombol.classList.remove("recording");
        tombol.textContent = "🎤";
        tombol.title = "Bicara untuk mengisi";
    });

    recognition.addEventListener("error", (event) => {
        console.error("Speech recognition error:", event.error);

        const pesanError = {
            "not-allowed": "Akses mikrofon ditolak. Izinkan akses mikrofon di pengaturan browser.",
            "no-speech": "Tidak ada suara yang terdengar. Coba lagi.",
            "audio-capture": "Mikrofon tidak ditemukan."
        };

        tampilkanError(
            "🎤 " + (pesanError[event.error] || "Gagal menangkap suara, coba lagi atau ketik manual.")
        );
    });

    recognition.addEventListener("result", (event) => {
        inputEl.value = event.results[0][0].transcript;
        saatSelesai();
    });

    tombol.addEventListener("click", () => {
        if (sedangMendengarkan) {
            recognition.stop();
            return;
        }

        inputEl.value = "";
        try {
            recognition.start();
        } catch (error) {
            console.error("Gagal memulai input suara:", error);
        }
    });
}

// Mic untuk tab Chat
pasangMic(
    document.getElementById("mic-btn"),
    userInput,
    sendMessage,
    (pesan) => addBotMessage(pesan)
);

const fMood = document.getElementById("f-mood");
const fAktivitas = document.getElementById("f-aktivitas");
const fGenre = document.getElementById("f-genre");
const fBahasa = document.getElementById("f-bahasa");
const filterResult = document.getElementById("filter-result");

async function loadFilters() {
    try {
        const res = await fetch("/filters");
        const data = await res.json();

        (data.mood || []).forEach((m) => {
            const opt = el("option", null, m.label);
            opt.value = m.value;
            fMood.appendChild(opt);
        });

        (data.aktivitas || []).forEach((a) => {
            const opt = el("option", null, a.label);
            opt.value = a.value;
            fAktivitas.appendChild(opt);
        });

        (data.genre || []).forEach((g) => {
            const opt = el("option", null, g);
            opt.value = g;
            fGenre.appendChild(opt);
        });

        (data.bahasa || []).forEach((b) => {
            const opt = el("option", null, b);
            opt.value = b;
            fBahasa.appendChild(opt);
        });
    } catch (error) {
        console.error("Gagal memuat filter:", error);
    }
}

document.getElementById("filter-btn").addEventListener("click", async () => {
    filterResult.innerHTML = "";
    filterResult.appendChild(el("div", "empty-state", "Mencari..."));

    try {
        const res = await fetch("/recommend", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                mood: fMood.value,
                aktivitas: fAktivitas.value,
                genre: fGenre.value,
                bahasa: fBahasa.value
            })
        });

        const data = await res.json();
        renderList(filterResult, data, "😕 Tidak ada lagu yang cocok dengan kombinasi ini.");
    } catch (error) {
        filterResult.innerHTML = "";
        filterResult.appendChild(el("div", "error-state", "Gagal memuat rekomendasi."));
        console.error(error);
    }
});

loadFilters();

const searchInput = document.getElementById("search-input");
const searchBtn = document.getElementById("search-btn");
const searchResult = document.getElementById("search-result");

async function searchSong() {
    const query = searchInput.value.trim();
    if (!query) return;

    searchResult.innerHTML = "";
    searchResult.appendChild(el("div", "empty-state", "Mencari..."));

    try {
        const res = await fetch("/search-song", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ query })
        });

        const data = await res.json();

        if (!res.ok || (data && data.error)) {
            searchResult.innerHTML = "";
            searchResult.appendChild(el("div", "error-state", (data && data.error) || "Terjadi kesalahan."));
            return;
        }

        renderList(searchResult, data, "😕 Tidak ada hasil.");
    } catch (error) {
        searchResult.innerHTML = "";
        searchResult.appendChild(el("div", "error-state", "Gagal menghubungi server."));
        console.error(error);
    }
}

searchBtn.addEventListener("click", searchSong);
searchInput.addEventListener("keypress", (e) => {
    if (e.key === "Enter") searchSong();
});

// Mic untuk tab Cari Lagu
pasangMic(
    document.getElementById("search-mic-btn"),
    searchInput,
    searchSong,
    (pesan) => {
        searchResult.innerHTML = "";
        searchResult.appendChild(el("div", "error-state", pesan));
    }
);