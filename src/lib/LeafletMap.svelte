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
            .replace(/[-]/g, ' ') // Remplacer les tirets par des espaces
            .replace(/[^a-z0-9\s]/g, '') // Supprimer autres caractères (points, apostrophes, etc.)
            .trim()
            .replace(/\s+/g, ' '); // Normaliser les espaces multiples
    }

    function searchStation() {
        if (!cityData || !stationInput.trim()) return;

        const searchTerm = normalizeStationName(stationInput);
        console.log('🔍 Recherche:', {
            input: stationInput,
            normalized: searchTerm
        });

        // Debug: Afficher toutes les stations normalisées
        const allStations = cityData.metro.stations.map(s => ({
            original: s.properties.nom,
            normalized: normalizeStationName(s.properties.nom)
        }));
        console.log('📍 Stations disponibles:', allStations);

        const foundStations = cityData.metro.stations.filter(station => {
            const stationNormalized = normalizeStationName(station.properties.nom);
            const match = stationNormalized === searchTerm;
            if (match) {
                console.log('✅ Match trouvé:', station.properties.nom, '→', stationNormalized);
            }
            return match;
        });

        console.log('🎯 Stations trouvées:', foundStations.length);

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

        // Utiliser CartoDB Light (style minimal)
        leaflet.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
            maxZoom: 20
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
    <!-- Panneau de statistiques en haut -->
    {#if cityData}
        {@const lineStats = getLineStats()}
        <div class="stats-panel">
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
            
            <!-- Actions en version compact -->
            <div class="game-actions-compact">
                <button class="action-btn" onclick={exportGameData} title="Exporter">
                    💾
                </button>
                <button class="action-btn" onclick={importGameData} title="Importer">
                    📁
                </button>
                <button class="action-btn reset-btn" onclick={() => cityData && resetGameData(cityData.name)} title="Reset">
                    🗑️
                </button>
            </div>
        </div>
    {/if}

    <!-- Feedback en overlay -->
    {#if feedbackMessage}
        <div class="feedback-overlay {feedbackType}">
            {feedbackMessage}
        </div>
    {/if}
</div>

<!-- Input de recherche en bas de page -->
<div class="search-container">
    <form class="search-form" onsubmit={(e) => { e.preventDefault(); searchStation(); }}>
        <div class="search-input-group">
            <input 
                bind:value={stationInput}
                placeholder="Nom de la station..."
                class="search-input"
                autocomplete="off"
            />
            <button type="submit" class="search-btn">
                🔍
            </button>
        </div>
    </form>
</div>

<div bind:this={mapElement} class="map-container"></div>

<style>
    @import 'leaflet/dist/leaflet.css';
    
    /* Interface de jeu repositionnée */
    .game-interface {
        position: fixed;
        top: 80px;
        right: 20px;
        z-index: 1000;
        width: 300px;
        pointer-events: none;
    }
    
    .game-interface > * {
        pointer-events: auto;
    }
    
    /* Panneau de statistiques compact */
    .stats-panel {
        background: rgba(255, 255, 255, 0.95);
        border-radius: 12px;
        padding: 16px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.2);
        margin-bottom: 12px;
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
    
    /* Input de recherche en bas */
    .search-container {
        position: fixed;
        bottom: 30px;
        left: 50%;
        transform: translateX(-50%);
        z-index: 1000;
        width: 100%;
        max-width: 500px;
        padding: 0 20px;
    }
    
    .search-form {
        width: 100%;
    }
    
    .search-input-group {
        display: flex;
        background: rgba(255, 255, 255, 0.95);
        border-radius: 25px;
        padding: 4px;
        box-shadow: 0 6px 25px rgba(0, 0, 0, 0.15);
        backdrop-filter: blur(12px);
        border: 2px solid rgba(255, 255, 255, 0.3);
    }
    
    .search-input {
        flex: 1;
        padding: 14px 20px;
        border: none;
        background: transparent;
        outline: none;
        font-size: 16px;
        border-radius: 20px;
        color: #333;
    }
    
    .search-input::placeholder {
        color: #999;
    }
    
    .search-btn {
        width: 50px;
        height: 50px;
        border: none;
        background: #007bff;
        color: white;
        border-radius: 50%;
        cursor: pointer;
        font-size: 18px;
        transition: all 0.2s ease;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    
    .search-btn:hover {
        background: #0056b3;
        transform: scale(1.05);
    }
    
    .search-btn:active {
        transform: scale(0.95);
    }
    
    /* Feedback overlay */
    .feedback-overlay {
        position: fixed;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        z-index: 1001;
        padding: 16px 24px;
        border-radius: 12px;
        font-weight: 500;
        font-size: 15px;
        box-shadow: 0 6px 25px rgba(0, 0, 0, 0.2);
        backdrop-filter: blur(8px);
        animation: feedbackPulse 0.3s ease-out;
        max-width: 90vw;
        text-align: center;
    }
    
    .feedback-overlay.success {
        background: rgba(40, 167, 69, 0.95);
        color: white;
        border: 2px solid rgba(255, 255, 255, 0.3);
    }
    
    .feedback-overlay.error {
        background: rgba(220, 53, 69, 0.95);
        color: white;
        border: 2px solid rgba(255, 255, 255, 0.3);
    }
    
    @keyframes feedbackPulse {
        0% { transform: translate(-50%, -50%) scale(0.8); opacity: 0; }
        100% { transform: translate(-50%, -50%) scale(1); opacity: 1; }
    }
    
    /* Carte */
    .map-container {
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        z-index: 0;
    }
    
    /* Responsive Design */
    @media (max-width: 768px) {
        .game-interface {
            top: 80px;
            left: 10px;
            right: 10px;
            width: auto;
        }
        
        .stats-panel {
            padding: 12px;
        }
        
        .stats-header h3 {
            font-size: 14px;
        }
        
        .search-container {
            bottom: 20px;
            padding: 0 15px;
        }
        
        .search-input {
            padding: 12px 16px;
            font-size: 16px;
        }
        
        .search-btn {
            width: 44px;
            height: 44px;
        }
    }
    
    @media (max-width: 480px) {
        .game-interface {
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
        
        .search-container {
            bottom: 15px;
            padding: 0 10px;
        }
        
        .feedback-overlay {
            padding: 12px 18px;
            font-size: 14px;
        }
    }
</style>