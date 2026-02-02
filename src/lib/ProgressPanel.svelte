<script lang="ts">
    interface CityData {
        name: string;
        center: [number, number];
        zoom: number;
        line_colors: Record<string, string>;
        metro: {
            stations: any[];
            lines: any[];
        };
    }

    let { 
        cityData,
        discoveredStations,
        onExport,
        onImport,
        onReset
    }: {
        cityData: CityData | null,
        discoveredStations: Set<string>,
        onExport: () => void,
        onImport: () => void,
        onReset: () => void
    } = $props();

    function getLineStats() {
        if (!cityData) return {};
        
        const lineStats: Record<string, { total: number, discovered: number, percentage: number }> = {};
        const uniqueStationsByLine: Record<string, Set<string>> = {};
        
        // Count unique stations per line
        cityData.metro.stations.forEach(station => {
            const line = station.properties.ligne.toUpperCase();
            const stationName = station.properties.nom;
            
            if (!lineStats[line]) {
                lineStats[line] = { total: 0, discovered: 0, percentage: 0 };
                uniqueStationsByLine[line] = new Set();
            }
            
            uniqueStationsByLine[line].add(stationName);
        });
        
        // Set total unique stations per line
        Object.keys(lineStats).forEach(line => {
            lineStats[line].total = uniqueStationsByLine[line].size;
        });
        
        // Count discovered stations per line
        Object.keys(lineStats).forEach(line => {
            lineStats[line].discovered = Array.from(uniqueStationsByLine[line])
                .filter(stationName => discoveredStations.has(stationName)).length;
        });
        
        // Calculate percentages
        Object.keys(lineStats).forEach(line => {
            const stats = lineStats[line];
            stats.percentage = Math.round((stats.discovered / stats.total) * 100);
        });
        
        return lineStats;
    }
    
    function getUniqueStationsCount(): number {
        if (!cityData) return 0;
        const uniqueStations = new Set(cityData.metro.stations.map(s => s.properties.nom));
        return uniqueStations.size;
    }
</script>

{#if cityData}
    {@const lineStats = getLineStats()}
    <div class="progress-panel">
        <div class="stats-header">
            <h3>Progression - {cityData.name}</h3>
            <div class="total-progress">
                {discoveredStations.size}/{getUniqueStationsCount()}
            </div>
        </div>
        
        <div class="lines-stats">
            {#each Object.entries(lineStats) as [line, stats]}
                <div class="line-stats">
                    <div 
                        class="line-indicator" 
                        style="background-color: {cityData.line_colors[line]}"
                    >
                        {line}
                    </div>
                    <div class="line-info">
                        <div class="progress-bar">
                            <div 
                                class="progress-fill"
                                style="width: {stats.percentage}%; background-color: {cityData.line_colors[line]}"
                            ></div>
                        </div>
                        <span class="stats-text">{stats.discovered}/{stats.total} ({stats.percentage}%)</span>
                    </div>
                </div>
            {/each}
        </div>
        
        <!-- Actions -->
        <div class="game-actions-compact">
            <button class="action-btn" onclick={onExport} title="Exporter">
                💾
            </button>
            <button class="action-btn" onclick={onImport} title="Importer">
                📁
            </button>
            <button class="action-btn reset-btn" onclick={onReset} title="Reset">
                🗑️
            </button>
        </div>
    </div>
{/if}

<style>
    .progress-panel {
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 1000;
        width: 300px;
        background: rgba(255, 255, 255, 0.95);
        border-radius: 12px;
        padding: 16px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.2);
    }
    
    .stats-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 16px;
        padding-bottom: 12px;
        border-bottom: 2px solid #f0f0f0;
    }
    
    .stats-header h3 {
        margin: 0;
        font-size: 16px;
        color: #333;
        font-weight: 600;
    }
    
    .total-progress {
        background: #007bff;
        color: white;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 13px;
        font-weight: 600;
    }
    
    /* Statistiques par ligne */
    .lines-stats {
        display: flex;
        flex-direction: column;
        gap: 12px;
        margin-bottom: 16px;
    }
    
    .line-stats {
        display: flex;
        align-items: center;
        gap: 12px;
    }
    
    .line-indicator {
        width: 28px;
        height: 28px;
        border-radius: 50%;
        color: white;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 13px;
        font-weight: bold;
        flex-shrink: 0;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.2);
    }
    
    .line-info {
        flex: 1;
        display: flex;
        flex-direction: column;
        gap: 6px;
    }
    
    .progress-bar {
        width: 100%;
        height: 8px;
        background: #f0f0f0;
        border-radius: 4px;
        overflow: hidden;
    }
    
    .progress-fill {
        height: 100%;
        transition: width 0.4s ease;
        border-radius: 4px;
    }
    
    .stats-text {
        font-size: 12px;
        color: #666;
        font-weight: 500;
    }
    
    /* Actions compactes */
    .game-actions-compact {
        display: flex;
        gap: 8px;
        justify-content: center;
    }
    
    .action-btn {
        width: 36px;
        height: 36px;
        border: none;
        border-radius: 8px;
        cursor: pointer;
        font-size: 16px;
        background: #f8f9fa;
        border: 1px solid #dee2e6;
        transition: all 0.2s ease;
    }
    
    .action-btn:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
    }
    
    .action-btn:nth-child(1) { background: #e8f5e8; }
    .action-btn:nth-child(1):hover { background: #28a745; color: white; }
    
    .action-btn:nth-child(2) { background: #e3f2fd; }
    .action-btn:nth-child(2):hover { background: #007bff; color: white; }
    
    .reset-btn { background: #ffebee; }
    .reset-btn:hover { background: #dc3545; color: white; }
    
    /* Responsive */
    @media (max-width: 768px) {
        .progress-panel {
            top: 80px;
            left: 10px;
            right: 10px;
            width: auto;
        }
        
        .progress-panel {
            padding: 12px;
        }
        
        .stats-header h3 {
            font-size: 14px;
        }
    }
    
    @media (max-width: 480px) {
        .progress-panel {
            top: 70px;
            left: 8px;
            right: 8px;
        }
        
        .lines-stats {
            gap: 8px;
        }
        
        .line-indicator {
            width: 24px;
            height: 24px;
            font-size: 11px;
        }
    }
</style>