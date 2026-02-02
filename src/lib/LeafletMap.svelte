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

    // Effet pour sauvegarder automatiquement à chaque changement
    $effect(() => {
        if (cityData && discoveredStations.size > 0) {
            console.log('🔄 Auto-save triggered, stations:', discoveredStations.size);
            saveGameData(cityData.name);
        }
    });

    // Fonctions de sauvegarde
    function saveGameData(cityName: string) {
        if (typeof window === 'undefined') return;
        
        const stationsArray = Array.from(discoveredStations);
        const gameData = {
            discoveredStations: stationsArray,
            timestamp: Date.now(),
            cityName: cityName
        };
        
        const storageKey = `transport-guessr-${cityName.toLowerCase().replace(/\s+/g, '-')}`;
        try {
            const jsonData = JSON.stringify(gameData);
            localStorage.setItem(storageKey, jsonData);
            console.log('✅ Sauvegarde réussie:', {
                key: storageKey,
                stations: stationsArray,
                count: stationsArray.length
            });
        } catch (error) {
            console.error('❌ Erreur sauvegarde:', error);
        }
    }
    
    function loadGameData(cityName: string): Set<string> {
        if (typeof window === 'undefined') return new Set();
        
        const storageKey = `transport-guessr-${cityName.toLowerCase().replace(/\s+/g, '-')}`;
        try {
            const saved = localStorage.getItem(storageKey);
            console.log('🔍 Tentative chargement depuis:', storageKey);
            
            if (saved) {
                const gameData = JSON.parse(saved);
                const stations = gameData.discoveredStations || [];
                console.log('✅ Données trouvées:', {
                    stations: stations,
                    count: stations.length,
                    timestamp: new Date(gameData.timestamp).toLocaleString()
                });
                return new Set(stations);
            } else {
                console.log('ℹ️ Aucune sauvegarde trouvée pour:', storageKey);
            }
        } catch (error) {
            console.error('❌ Erreur chargement:', error);
        }
        return new Set();
    }
    
    function exportGameData() {
        if (!cityData) return;
        
        const gameData = {
            cityName: cityData.name,
            discoveredStations: Array.from(discoveredStations),
            timestamp: Date.now(),
            version: '1.0'
        };
        
        const dataStr = JSON.stringify(gameData, null, 2);
        const dataBlob = new Blob([dataStr], { type: 'application/json' });
        const url = URL.createObjectURL(dataBlob);
        
        const link = document.createElement('a');
        link.href = url;
        link.download = `transport-guessr-${cityData.name.toLowerCase()}-${new Date().toISOString().split('T')[0]}.json`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
        
        feedbackMessage = 'Données exportées avec succès !';
        feedbackType = 'success';
        setTimeout(() => {
            feedbackMessage = '';
            feedbackType = '';
        }, 3000);
    }
    
    function importGameData() {
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = '.json';
        
        input.onchange = (e) => {
            const file = (e.target as HTMLInputElement).files?.[0];
            if (!file) return;
            
            const reader = new FileReader();
            reader.onload = (e) => {
                try {
                    const content = e.target?.result as string;
                    const gameData = JSON.parse(content);
                    
                    if (gameData.cityName !== cityData?.name) {
                        feedbackMessage = `Erreur: Les données sont pour ${gameData.cityName}, pas ${cityData?.name}`;
                        feedbackType = 'error';
                        setTimeout(() => {
                            feedbackMessage = '';
                            feedbackType = '';
                        }, 4000);
                        return;
                    }
                    
                    discoveredStations = new Set(gameData.discoveredStations || []);
                    
                    // Sauvegarder les données importées
                    if (cityData) {
                        saveGameData(cityData.name);
                    }
                    
                    // Recharger l'affichage
                    if (cityData) {
                        initializeStationMarkers(cityData);
                    }
                    
                    feedbackMessage = `Données importées: ${gameData.discoveredStations?.length || 0} stations !`;
                    feedbackType = 'success';
                    setTimeout(() => {
                        feedbackMessage = '';
                        feedbackType = '';
                    }, 3000);
                } catch (error) {
                    console.error('Erreur import:', error);
                    feedbackMessage = 'Erreur lors de l\'import du fichier';
                    feedbackType = 'error';
                    setTimeout(() => {
                        feedbackMessage = '';
                        feedbackType = '';
                    }, 3000);
                }
            };
            reader.readAsText(file);
        };
        
        input.click();
    }
    
    function resetGameData(cityName: string) {
        if (typeof window === 'undefined') return;
        
        const storageKey = `transport-guessr-${cityName.toLowerCase().replace(/\s+/g, '-')}`;
        try {
            localStorage.removeItem(storageKey);
            discoveredStations = new Set();
            
            // Recharger l'affichage avec les stations réinitialisées
            if (cityData) {
                initializeStationMarkers(cityData);
            }
            
            feedbackMessage = 'Progression réinitialisée !';
            feedbackType = 'success';
            setTimeout(() => {
                feedbackMessage = '';
                feedbackType = '';
            }, 2000);
        } catch (error) {
            console.warn('Impossible de réinitialiser les données:', error);
        }
    }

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
    
    function initializeStationMarkers(data: CityData) {
        if (!map) return;
        
        const leaflet = (window as any).L;
        if (!leaflet) return;
        
        // Clear existing station markers
        stationLayers.forEach(layer => {
            if (map.hasLayer(layer)) {
                map.removeLayer(layer);
            }
        });
        stationMarkersMap.clear();
        stationLayers = [];
        
        // Add station markers with current discovered state
        leaflet.geoJSON(data.metro.stations, {
            pointToLayer: (feature: any, latlng: L.LatLng) => {
                const ligne = feature.properties?.ligne?.toUpperCase() || 'A';
                const color = data.line_colors[ligne] || '#ff0000';
                const stationName = feature.properties.nom;
                const isDiscovered = discoveredStations.has(stationName);
                
                return leaflet.circleMarker(latlng, {
                    radius: isDiscovered ? 8 : 6,
                    fillColor: color,
                    color: isDiscovered ? '#ffff00' : '#000',
                    weight: isDiscovered ? 3 : 1,
                    opacity: isDiscovered ? 1 : 0.3,
                    fillOpacity: isDiscovered ? 1 : 0.3
                });
            },
            onEachFeature: (feature: any, layer: L.Layer) => {
                if (feature.properties && feature.properties.nom) {
                    const stationName = feature.properties.nom;
                    const ligne = feature.properties.ligne.toUpperCase();
                    const isDiscovered = discoveredStations.has(stationName);
                    
                    if (isDiscovered) {
                        (layer as any).bindPopup(`
                            <strong>✓ ${stationName}</strong><br>
                            Ligne: ${ligne}<br>
                            <em>Découverte !</em>
                        `);
                    } else {
                        (layer as any).bindPopup(`
                            <strong>??? Station</strong><br>
                            Ligne: ${ligne}<br>
                            <em>Trouvez le nom pour découvrir !</em>
                        `);
                    }
                    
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
        
        // Charger les données sauvegardées du joueur AVANT d'initialiser la carte
        const savedStations = loadGameData(data.name);
        discoveredStations = savedStations;
        console.log('Stations chargées au démarrage:', Array.from(savedStations));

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

        // Ajouter les stations de métro avec état sauvegardé
        if (data.metro.stations) {
            initializeStationMarkers(data);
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
                <div class="stats-summary">
                    Total: {discoveredStations.size}/{getUniqueStationsCount()} stations découvertes
                </div>
            </div>
            
            <div class="game-actions">
                <button 
                    class="action-button export-button" 
                    onclick={exportGameData}
                    title="Exporter vos données"
                >
                    💾 Export
                </button>
                <button 
                    class="action-button import-button" 
                    onclick={importGameData}
                    title="Importer des données"
                >
                    📁 Import
                </button>
                <button 
                    class="action-button reset-button" 
                    onclick={() => cityData && resetGameData(cityData.name)}
                    title="Réinitialiser la progression"
                >
                    🗑️ Reset
                </button>
            </div>
            
            <div class="debug-info">
                <small>Sauvegardé: {discoveredStations.size} stations</small>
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
    }
    
    .stats-summary {
        font-size: 13px;
        font-weight: 500;
        color: #555;
        text-align: center;
    }
    
    .game-actions {
        margin-top: 10px;
        display: flex;
        gap: 5px;
        justify-content: center;
    }
    
    .action-button {
        padding: 6px 10px;
        border: none;
        border-radius: 4px;
        font-size: 11px;
        cursor: pointer;
        white-space: nowrap;
        flex: 1;
        transition: background-color 0.2s;
    }
    
    .export-button {
        background: #28a745;
        color: white;
    }
    
    .export-button:hover {
        background: #1e7e34;
    }
    
    .import-button {
        background: #007bff;
        color: white;
    }
    
    .import-button:hover {
        background: #0056b3;
    }
    
    .reset-button {
        background: #dc3545;
        color: white;
    }
    
    .reset-button:hover {
        background: #c82333;
    }
    
    .debug-info {
        margin-top: 8px;
        text-align: center;
        opacity: 0.7;
        font-size: 11px;
        color: #666;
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