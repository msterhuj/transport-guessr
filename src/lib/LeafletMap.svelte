<script lang="ts">
    import { onMount, onDestroy } from 'svelte';
    import type * as L from 'leaflet';

    interface CityConfig {
        dataFile: string;
    }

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

    let { config }: { config: CityConfig } = $props();

    let mapElement: HTMLDivElement;
    let map: L.Map;
    let cityData = $state<CityData | null>(null);
    let discoveredStations = $state(new Set<string>());
    let stationInput = $state('');
    let feedbackMessage = $state('');
    let feedbackType = $state<'success' | 'error' | ''>('');
    let stationLayers: L.Layer[] = [];
    let stationMarkersMap = new Map<string, L.Layer[]>(); // Map station name to its markers

    async function loadCityData(): Promise<CityData | null> {
        try {
            const response = await fetch(`/${config.dataFile}`);
            const data: CityData = await response.json();
            cityData = data;
            return data;
        } catch (error) {
            console.error('Erreur lors du chargement des données de la ville:', error);
            return null;
        }
    }

    function normalizeStationName(name: string): string {
        return name.toLowerCase()
            .normalize('NFD')
            .replace(/[\u0300-\u036f]/g, '') // Supprimer les accents
            .replace(/[^a-z0-9\s]/g, '') // Garder seulement lettres, chiffres et espaces
            .trim()
            .replace(/\s+/g, ' '); // Normaliser les espaces
    }

    function searchStation() {
        if (!cityData || !stationInput.trim()) return;

        const searchTerm = normalizeStationName(stationInput);
        const foundStations = cityData.metro.stations.filter(station => 
            normalizeStationName(station.properties.nom) === searchTerm
        );

        if (foundStations.length > 0) {
            const stationName = foundStations[0].properties.nom;
            if (discoveredStations.has(stationName)) {
                feedbackMessage = `${stationName} déjà découverte !`;
                feedbackType = 'error';
            } else {
                discoveredStations = new Set([...discoveredStations, stationName]);
                const lines = foundStations.map(s => s.properties.ligne.toUpperCase()).join(' + ');
                feedbackMessage = `Bravo ! Station ${stationName} découverte ! (Ligne${foundStations.length > 1 ? 's' : ''}: ${lines})`;
                feedbackType = 'success';
                // Highlight all instances of the station on map
                foundStations.forEach(station => {
                    highlightDiscoveredStation(station);
                });

                // Center map on first station instance
                const coords = foundStations[0].geometry.coordinates;
                map?.setView([coords[1], coords[0]], Math.max(map.getZoom(), 15));
            }
        } else {
            feedbackMessage = 'Station non trouvée. Essayez encore !';
            feedbackType = 'error';
        }

        stationInput = '';
        setTimeout(() => {
            feedbackMessage = '';
            feedbackType = '';
        }, 3000);
    }

    function highlightDiscoveredStation(station: any) {
        if (!map) return;
        
        const leaflet = (window as any).L; // Access leaflet from global
        if (!leaflet) return;

        const coords = station.geometry.coordinates;
        const ligne = station.properties?.ligne?.toUpperCase() || 'A';
        const color = cityData?.line_colors[ligne] || '#ff0000';
        
        const highlightMarker = leaflet.circleMarker([coords[1], coords[0]], {
            radius: 12,
            fillColor: color,
            color: '#ffff00',
            weight: 3,
            opacity: 1,
            fillOpacity: 1
        }).addTo(map);
        
        highlightMarker.bindPopup(`
            <strong>✓ ${station.properties.nom}</strong><br>
            Ligne: ${station.properties.ligne.toUpperCase()}<br>
            <em>Découverte !</em>
        `);
    }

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

    onMount(async () => {
        const leaflet = await import('leaflet');
        
        // Store leaflet globally for use in other functions
        (window as any).L = leaflet;
        
        // Charger les données de la ville
        const data = await loadCityData();
        if (!data) return;

        // Centrer la carte sur la ville
        map = leaflet.map(mapElement).setView(data.center, data.zoom);

        leaflet.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        }).addTo(map);

        // Ajouter les lignes de métro avec les couleurs appropriées
        if (data.metro.lines) {
            leaflet.geoJSON(data.metro.lines, {
                style: (feature) => {
                    const ligne = feature?.properties?.ligne?.toUpperCase() || 'A';
                    const color = data.line_colors[ligne] || '#ff7800';
                    return {
                        color: color,
                        weight: 4,
                        opacity: 0.8
                    };
                }
            }).addTo(map);
        }

        // Ajouter les stations de métro avec couleurs par ligne (cachées initialement)
        if (data.metro.stations) {
            leaflet.geoJSON(data.metro.stations, {
                pointToLayer: (feature: any, latlng: L.LatLng) => {
                    const ligne = feature.properties?.ligne?.toUpperCase() || 'A';
                    const color = data.line_colors[ligne] || '#ff0000';
                    return leaflet.circleMarker(latlng, {
                        radius: 6,
                        fillColor: color,
                        color: '#000',
                        weight: 1,
                        opacity: 0.3,
                        fillOpacity: 0.3
                    });
                },
                onEachFeature: (feature: any, layer: L.Layer) => {
                    if (feature.properties && feature.properties.nom) {
                        const stationName = feature.properties.nom;
                        const ligne = feature.properties.ligne.toUpperCase();
                        
                        (layer as any).bindPopup(`
                            <strong>??? Station</strong><br>
                            Ligne: ${ligne}<br>
                            <em>Trouvez le nom pour découvrir !</em>
                        `);
                        
                        // Store marker by station name for easy access
                        if (!stationMarkersMap.has(stationName)) {
                            stationMarkersMap.set(stationName, []);
                        }
                        stationMarkersMap.get(stationName)?.push(layer);
                        
                        stationLayers.push(layer);
                    }
                }
            }).addTo(map);
        }
    });

    onDestroy(async () => {
        if(map) {
            console.log('Unloading Leaflet map.');
            map.remove();
        }
    });
</script>


<div class="game-interface">
    <!-- Input de recherche -->
    <div class="search-panel">
        <form onsubmit={(e) => { e.preventDefault(); searchStation(); }}>
            <input 
                bind:value={stationInput}
                placeholder="Nom de la station..."
                class="station-input"
                autocomplete="off"
            />
            <button type="submit" class="search-button">
                🔍 Chercher
            </button>
        </form>
        
        {#if feedbackMessage}
            <div class="feedback {feedbackType}">
                {feedbackMessage}
            </div>
        {/if}
    </div>

    <!-- Statistiques par ligne -->
    {#if cityData}
        {@const lineStats = getLineStats()}
        <div class="stats-panel">
            <h3>Progression</h3>
            {#each Object.entries(lineStats) as [line, stats]}
                <div class="line-stats">
                    <div 
                        class="line-indicator" 
                        style="background-color: {cityData.line_colors[line]}"
                    >
                        {line}
                    </div>
                    <div class="line-info">
                        <span class="line-progress">{stats.discovered}/{stats.total}</span>
                        <div class="progress-bar">
                            <div 
                                class="progress-fill"
                                style="width: {stats.percentage}%; background-color: {cityData.line_colors[line]}"
                            ></div>
                        </div>
                        <span class="percentage">{stats.percentage}%</span>
                    </div>
                </div>
            {/each}
            
            <div class="total-stats">
                Total: {discoveredStations.size}/{getUniqueStationsCount()} stations découvertes
            </div>
        </div>
    {/if}
</div>

<div bind:this={mapElement} class="map-container"></div>

<style>
    @import 'leaflet/dist/leaflet.css';
    
    .game-interface {
        position: fixed;
        top: 70px;
        left: 20px;
        z-index: 1000;
        display: flex;
        flex-direction: column;
        gap: 15px;
        max-width: 320px;
    }
    
    .search-panel {
        background: rgba(255, 255, 255, 0.95);
        border-radius: 8px;
        padding: 15px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        backdrop-filter: blur(10px);
    }
    
    .search-panel form {
        display: flex;
        gap: 8px;
    }
    
    .station-input {
        flex: 1;
        padding: 8px 12px;
        border: 2px solid #ddd;
        border-radius: 6px;
        font-size: 14px;
        outline: none;
    }
    
    .station-input:focus {
        border-color: #007bff;
    }
    
    .search-button {
        padding: 8px 12px;
        background: #007bff;
        color: white;
        border: none;
        border-radius: 6px;
        font-size: 14px;
        cursor: pointer;
        white-space: nowrap;
    }
    
    .search-button:hover {
        background: #0056b3;
    }
    
    .feedback {
        margin-top: 10px;
        padding: 8px 12px;
        border-radius: 4px;
        font-size: 13px;
        font-weight: 500;
    }
    
    .feedback.success {
        background: #d4edda;
        color: #155724;
        border: 1px solid #c3e6cb;
    }
    
    .feedback.error {
        background: #f8d7da;
        color: #721c24;
        border: 1px solid #f5c6cb;
    }
    
    .stats-panel {
        background: rgba(255, 255, 255, 0.95);
        border-radius: 8px;
        padding: 15px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        backdrop-filter: blur(10px);
    }
    
    .stats-panel h3 {
        margin: 0 0 12px 0;
        font-size: 16px;
        color: #333;
    }
    
    .line-stats {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 8px;
    }
    
    .line-indicator {
        width: 24px;
        height: 24px;
        border-radius: 50%;
        color: white;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 12px;
        font-weight: bold;
        flex-shrink: 0;
    }
    
    .line-info {
        flex: 1;
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 12px;
    }
    
    .line-progress {
        min-width: 35px;
        font-weight: 500;
    }
    
    .progress-bar {
        flex: 1;
        height: 8px;
        background: #eee;
        border-radius: 4px;
        overflow: hidden;
    }
    
    .progress-fill {
        height: 100%;
        transition: width 0.3s ease;
    }
    
    .percentage {
        min-width: 32px;
        text-align: right;
        font-weight: 500;
    }
    
    .total-stats {
        margin-top: 12px;
        padding-top: 12px;
        border-top: 1px solid #eee;
        font-size: 13px;
        font-weight: 500;
        color: #555;
    }
    
    .map-container {
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        z-index: 0;
    }
</style>