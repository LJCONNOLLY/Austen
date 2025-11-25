/**
 * Jane Austen Text Analysis - Frontend JavaScript
 */

// Color palette for charts
const COLORS = {
    emma: '#E74C3C',
    mansfield: '#3498DB',
    northanger: '#2ECC71',
    persuasion: '#9B59B6',
    pride: '#F39C12',
    sense: '#1ABC9C'
};

const NOVEL_NAMES = {
    emma: 'Emma',
    mansfield: 'Mansfield Park',
    northanger: 'Northanger Abbey',
    persuasion: 'Persuasion',
    pride: 'Pride and Prejudice',
    sense: 'Sense and Sensibility'
};

// Chart instances (for cleanup)
let charts = {};

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    if (!analysisData) return;

    initTabs();
    initOverviewTab();
    initWordsTab();
    initCharactersTab();
    initTopicsTab();
    initCompareTab();
});

/**
 * Tab Navigation
 */
function initTabs() {
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');

    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabId = btn.dataset.tab;

            // Update buttons
            tabBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            // Update content
            tabContents.forEach(content => {
                content.classList.remove('active');
                if (content.id === tabId) {
                    content.classList.add('active');
                }
            });
        });
    });
}

/**
 * Overview Tab
 */
function initOverviewTab() {
    const ctx = document.getElementById('wordCountChart').getContext('2d');

    const novels = Object.keys(analysisData.novels);
    const labels = novels.map(k => NOVEL_NAMES[k]);
    const wordCounts = novels.map(k => analysisData.novels[k].stats.word_count);
    const colors = novels.map(k => COLORS[k]);

    charts.wordCount = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Word Count',
                data: wordCounts,
                backgroundColor: colors,
                borderColor: colors,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: value => value.toLocaleString()
                    }
                }
            }
        }
    });
}

/**
 * Words Tab
 */
function initWordsTab() {
    const novelSelect = document.getElementById('novel-select');

    // Initialize with first novel
    updateWordCharts(novelSelect.value);

    // Update on selection change
    novelSelect.addEventListener('change', (e) => {
        updateWordCharts(e.target.value);
    });
}

function updateWordCharts(novelKey) {
    const novelData = analysisData.novels[novelKey];

    // Destroy existing charts
    if (charts.wordFreq) charts.wordFreq.destroy();
    if (charts.distinctive) charts.distinctive.destroy();

    // Word Frequency Chart
    const freqCtx = document.getElementById('wordFreqChart').getContext('2d');
    const topWords = novelData.word_frequencies.slice(0, 20);

    charts.wordFreq = new Chart(freqCtx, {
        type: 'bar',
        data: {
            labels: topWords.map(w => w[0]),
            datasets: [{
                label: 'Frequency',
                data: topWords.map(w => w[1]),
                backgroundColor: COLORS[novelKey],
                borderColor: COLORS[novelKey],
                borderWidth: 1
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            plugins: {
                legend: { display: false }
            }
        }
    });

    // Distinctive Words Chart
    const distCtx = document.getElementById('distinctiveChart').getContext('2d');
    const distinctive = novelData.distinctive_words.slice(0, 15);

    charts.distinctive = new Chart(distCtx, {
        type: 'bar',
        data: {
            labels: distinctive.map(w => w[0]),
            datasets: [{
                label: 'TF-IDF Score',
                data: distinctive.map(w => w[1]),
                backgroundColor: COLORS[novelKey] + '99',
                borderColor: COLORS[novelKey],
                borderWidth: 1
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            plugins: {
                legend: { display: false }
            },
            scales: {
                x: {
                    ticks: {
                        callback: value => value.toFixed(3)
                    }
                }
            }
        }
    });

    // Update Word Cloud
    updateWordCloud(novelKey);
}

function updateWordCloud(novelKey) {
    const container = document.getElementById('wordCloud');
    container.innerHTML = '';

    const words = analysisData.novels[novelKey].word_frequencies.slice(0, 50);
    const maxFreq = words[0][1];
    const minFreq = words[words.length - 1][1];

    words.forEach(([word, freq]) => {
        const span = document.createElement('span');
        span.className = 'word-cloud-word';
        span.textContent = word;

        // Scale font size based on frequency
        const scale = (freq - minFreq) / (maxFreq - minFreq);
        const fontSize = 0.8 + (scale * 2);
        span.style.fontSize = fontSize + 'rem';

        // Color based on frequency
        const hue = 30 + (scale * 20);
        const lightness = 50 - (scale * 20);
        span.style.color = `hsl(${hue}, 70%, ${lightness}%)`;

        container.appendChild(span);
    });
}

/**
 * Characters Tab
 */
function initCharactersTab() {
    const novelSelect = document.getElementById('char-novel-select');

    // Initialize with first novel
    updateCharacterChart(novelSelect.value);

    // Update on selection change
    novelSelect.addEventListener('change', (e) => {
        updateCharacterChart(e.target.value);
    });
}

function updateCharacterChart(novelKey) {
    const novelData = analysisData.novels[novelKey];

    // Destroy existing chart
    if (charts.character) charts.character.destroy();

    // Character Chart
    const ctx = document.getElementById('characterChart').getContext('2d');
    const characters = novelData.characters.slice(0, 15);

    charts.character = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: characters.map(c => c[0]),
            datasets: [{
                label: 'Mentions',
                data: characters.map(c => c[1]),
                backgroundColor: COLORS[novelKey],
                borderColor: COLORS[novelKey],
                borderWidth: 1
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            }
        }
    });

    // Update Character List
    const listContainer = document.getElementById('characterListContainer');
    listContainer.innerHTML = '';

    novelData.characters.forEach(([name, count]) => {
        const div = document.createElement('div');
        div.className = 'character-item';
        div.innerHTML = `
            <span class="character-name">${name}</span>
            <span class="character-count">${count.toLocaleString()}</span>
        `;
        listContainer.appendChild(div);
    });
}

/**
 * Topics Tab
 */
function initTopicsTab() {
    const ctx = document.getElementById('topicDistChart').getContext('2d');

    const novels = Object.keys(analysisData.topic_distributions);
    const topics = analysisData.topics;

    const datasets = novels.map(novelKey => ({
        label: NOVEL_NAMES[novelKey],
        data: analysisData.topic_distributions[novelKey],
        backgroundColor: COLORS[novelKey],
        borderColor: COLORS[novelKey],
        borderWidth: 1
    }));

    charts.topicDist = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: topics.map(t => t.label),
            datasets: datasets
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Topic Weight'
                    }
                }
            }
        }
    });
}

/**
 * Compare Tab
 */
function initCompareTab() {
    const select1 = document.getElementById('compare-novel-1');
    const select2 = document.getElementById('compare-novel-2');

    // Initialize
    updateCompareView(select1.value, select2.value);

    // Update on selection change
    select1.addEventListener('change', () => {
        updateCompareView(select1.value, select2.value);
    });

    select2.addEventListener('change', () => {
        updateCompareView(select1.value, select2.value);
    });

    // Common words chart
    initCommonWordsChart();
}

function updateCompareView(novel1, novel2) {
    const data1 = analysisData.novels[novel1];
    const data2 = analysisData.novels[novel2];

    // Destroy existing chart
    if (charts.compare) charts.compare.destroy();

    // Find common words between both novels
    const words1 = new Map(data1.word_frequencies);
    const words2 = new Map(data2.word_frequencies);

    const commonWords = [];
    words1.forEach((freq, word) => {
        if (words2.has(word)) {
            commonWords.push({
                word: word,
                freq1: freq,
                freq2: words2.get(word)
            });
        }
    });

    // Sort by total frequency and take top 15
    commonWords.sort((a, b) => (b.freq1 + b.freq2) - (a.freq1 + a.freq2));
    const topCommon = commonWords.slice(0, 15);

    // Create comparison chart
    const ctx = document.getElementById('compareWordsChart').getContext('2d');

    charts.compare = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: topCommon.map(w => w.word),
            datasets: [
                {
                    label: NOVEL_NAMES[novel1],
                    data: topCommon.map(w => w.freq1),
                    backgroundColor: COLORS[novel1],
                    borderColor: COLORS[novel1],
                    borderWidth: 1
                },
                {
                    label: NOVEL_NAMES[novel2],
                    data: topCommon.map(w => w.freq2),
                    backgroundColor: COLORS[novel2],
                    borderColor: COLORS[novel2],
                    borderWidth: 1
                }
            ]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });

    // Update stats comparison
    const statsContainer = document.getElementById('compareStatsContainer');
    statsContainer.innerHTML = `
        <div class="compare-stat-row">
            <span class="compare-stat-label">Metric</span>
            <span class="compare-stat-value"><strong>${NOVEL_NAMES[novel1]}</strong></span>
            <span class="compare-stat-value"><strong>${NOVEL_NAMES[novel2]}</strong></span>
        </div>
        <div class="compare-stat-row">
            <span class="compare-stat-label">Year</span>
            <span class="compare-stat-value">${data1.metadata.year}</span>
            <span class="compare-stat-value">${data2.metadata.year}</span>
        </div>
        <div class="compare-stat-row">
            <span class="compare-stat-label">Words</span>
            <span class="compare-stat-value">${data1.stats.word_count.toLocaleString()}</span>
            <span class="compare-stat-value">${data2.stats.word_count.toLocaleString()}</span>
        </div>
        <div class="compare-stat-row">
            <span class="compare-stat-label">Sentences</span>
            <span class="compare-stat-value">${data1.stats.sentence_count.toLocaleString()}</span>
            <span class="compare-stat-value">${data2.stats.sentence_count.toLocaleString()}</span>
        </div>
        <div class="compare-stat-row">
            <span class="compare-stat-label">Unique Words</span>
            <span class="compare-stat-value">${data1.stats.unique_words.toLocaleString()}</span>
            <span class="compare-stat-value">${data2.stats.unique_words.toLocaleString()}</span>
        </div>
        <div class="compare-stat-row">
            <span class="compare-stat-label">Top Character</span>
            <span class="compare-stat-value">${data1.characters[0] ? data1.characters[0][0] : 'N/A'}</span>
            <span class="compare-stat-value">${data2.characters[0] ? data2.characters[0][0] : 'N/A'}</span>
        </div>
    `;
}

function initCommonWordsChart() {
    const comparison = analysisData.comparison;
    if (!comparison || !comparison.common_words) return;

    // Destroy existing chart
    if (charts.commonWords) charts.commonWords.destroy();

    const ctx = document.getElementById('commonWordsChart').getContext('2d');

    // Get top words by total frequency across all novels
    const wordTotals = [];
    Object.entries(comparison.common_words).forEach(([word, freqs]) => {
        const total = Object.values(freqs).reduce((a, b) => a + b, 0);
        wordTotals.push({ word, total, freqs });
    });

    wordTotals.sort((a, b) => b.total - a.total);
    const topWords = wordTotals.slice(0, 12);

    const novels = Object.keys(analysisData.novels);
    const datasets = novels.map(novelKey => ({
        label: NOVEL_NAMES[novelKey],
        data: topWords.map(w => w.freqs[novelKey] || 0),
        backgroundColor: COLORS[novelKey],
        borderColor: COLORS[novelKey],
        borderWidth: 1
    }));

    charts.commonWords = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: topWords.map(w => w.word),
            datasets: datasets
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            },
            scales: {
                x: {
                    stacked: true
                },
                y: {
                    stacked: true,
                    title: {
                        display: true,
                        text: 'Frequency'
                    }
                }
            }
        }
    });
}
