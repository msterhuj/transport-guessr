<script lang="ts">
    let { 
        onSearch,
        stationInput = $bindable(''),
        feedbackMessage = $bindable(''),
        feedbackType = $bindable<'success' | 'error' | ''>('')
    }: {
        onSearch: (input: string) => void,
        stationInput?: string,
        feedbackMessage?: string,
        feedbackType?: 'success' | 'error' | ''
    } = $props();

    function handleSubmit(e: SubmitEvent) {
        e.preventDefault();
        onSearch(stationInput);
    }
</script>

<!-- Input de recherche en bas de page -->
<div class="search-container">
    <form class="search-form" onsubmit={handleSubmit}>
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

<!-- Feedback en overlay -->
{#if feedbackMessage}
    <div class="feedback-overlay {feedbackType}">
        {feedbackMessage}
    </div>
{/if}

<style>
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
    
    /* Responsive */
    @media (max-width: 768px) {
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