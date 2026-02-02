<script lang="ts">
  import { page } from '$app/stores';
  import { onMount } from 'svelte';
  import LeafletMap from '$lib/LeafletMap.svelte';
  
  $: city = $page.params.city;

  const cityConfigs = {
    'rennes': {
      dataFile: 'rennes.geojson'
    }
  };

  $: currentConfig = cityConfigs[city as keyof typeof cityConfigs];

  let cityData: { name: string } | null = null;

  // Charger les données de base de la ville pour affichage
  onMount(async () => {
    if (currentConfig) {
      try {
        const response = await fetch(`/${currentConfig.dataFile}`);
        const data = await response.json();
        cityData = { name: data.name };
      } catch (error) {
        console.error('Erreur lors du chargement des données:', error);
      }
    }
  });

  // Rediriger si la ville n'existe pas
  $: if (!currentConfig && typeof window !== 'undefined') {
    window.location.href = '/';
  }
</script>

<svelte:head>
  <title>Transport Guessr - {cityData?.name || 'Chargement...'}</title>
</svelte:head>

{#if currentConfig}
  <div class="game-container">
    <header class="game-header">
      <a href="/" class="back-button">
        <span class="back-arrow">←</span>
      </a>
      <div class="header-content">
        <span class="map-icon">🗺️</span>
        <h1>{cityData?.name || 'Chargement...'} Guessr</h1>
      </div>
    </header>
    
    <LeafletMap config={currentConfig} />
  </div>
{:else}
  <div class="error">
    <h1>Ville non trouvée</h1>
    <a href="/">Retour à l'accueil</a>
  </div>
{/if}

<style>
  .game-container {
    position: relative;
    height: 100vh;
    width: 100vw;
  }

  .game-header {
    position: fixed;
    top: 20px;
    left: 20px;
    background: rgba(255, 255, 255, 0.95);
    color: #333;
    padding: 0.75rem 1rem;
    display: flex;
    align-items: center;
    gap: 1rem;
    z-index: 1000;
    backdrop-filter: blur(12px);
    border-radius: 12px;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
    border: 1px solid rgba(255, 255, 255, 0.2);
    width: auto;
  }

  .back-button {
    color: #333;
    text-decoration: none;
    width: 36px;
    height: 36px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: all 0.3s ease;
    background: rgba(0, 0, 0, 0.05);
  }

  .back-button:hover {
    background: rgba(0, 0, 0, 0.1);
    transform: scale(1.1);
  }

  .back-arrow {
    font-size: 18px;
    font-weight: bold;
  }

  .header-content {
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }

  .map-icon {
    font-size: 20px;
  }

  .game-header h1 {
    margin: 0;
    font-size: 1.2rem;
    font-weight: 600;
  }

  .error {
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    height: 100vh;
    background: #ff6b6b;
    color: white;
    text-align: center;
  }

  .error a {
    color: white;
    margin-top: 1rem;
    text-decoration: underline;
  }
</style>