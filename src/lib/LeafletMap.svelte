<script lang="ts">
    import { onMount, onDestroy } from 'svelte';
    import Map from './Map.svelte';
    import SearchBar from './SearchBar.svelte';
    import ProgressPanel from './ProgressPanel.svelte';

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

    let cityData = $state<CityData | null>(null);
    let discoveredStations = $state(new Set<string>());
    let stationInput = $state('');
    let feedbackMessage = $state('');
    let feedbackType = $state<'success' | 'error' | ''>('');
    let mapComponent: Map;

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

    function searchStation(input: string) {
        if (!cityData || !input.trim()) return;

        const searchTerm = normalizeStationName(input);
        const foundStations = cityData.metro.stations.filter(station => {
            const stationNormalized = normalizeStationName(station.properties.nom);
            return stationNormalized === searchTerm;
        });

        if (foundStations.length > 0) {
            const stationName = foundStations[0].properties.nom;
            if (discoveredStations.has(stationName)) {
                feedbackMessage = `${stationName} déjà découverte !`;
                feedbackType = 'error';
            } else {
                discoveredStations = new Set([...discoveredStations, stationName]);
                
                // Sauvegarder IMMÉDIATEMENT
                if (cityData) {
                    console.log('💾 Sauvegarde immédiate de:', stationName);
                    setTimeout(() => saveGameData(cityData.name), 10);
                }
                
                const lines = foundStations.map(s => s.properties.ligne.toUpperCase()).join(' + ');
                feedbackMessage = `Bravo ! Station ${stationName} découverte ! (Ligne${foundStations.length > 1 ? 's' : ''}: ${lines})`;
                feedbackType = 'success';
                
                // Highlight stations on map
                mapComponent?.highlightStations(foundStations);
                mapComponent?.updateStationDisplay();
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
                    
                    if (cityData) {
                        saveGameData(cityData.name);
                    }
                    
                    mapComponent?.updateStationDisplay();
                    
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

    function resetGameData() {
        if (!cityData || typeof window === 'undefined') return;
        
        const storageKey = `transport-guessr-${cityData.name.toLowerCase().replace(/\s+/g, '-')}`;
        try {
            localStorage.removeItem(storageKey);
            discoveredStations = new Set();
            
            mapComponent?.updateStationDisplay();
            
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

    onMount(async () => {
        const data = await loadCityData();
        if (!data) return;
        
        const savedStations = loadGameData(data.name);
        discoveredStations = savedStations;
        console.log('Stations chargées au démarrage:', Array.from(savedStations));
    });
</script>

<Map 
    bind:this={mapComponent}
    {config} 
    {cityData} 
    {discoveredStations} 
/>

<SearchBar 
    onSearch={searchStation}
    bind:stationInput
    bind:feedbackMessage
    bind:feedbackType
/>

<ProgressPanel 
    {cityData}
    {discoveredStations}
    onExport={exportGameData}
    onImport={importGameData}
    onReset={resetGameData}
/>