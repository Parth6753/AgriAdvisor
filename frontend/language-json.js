/**
 * AgriAdvisor - Multi-Language Support System (JSON-based)
 * Supports: English, Hindi, Gujarati
 * Loads translations from JSON files
 */

// Global language management
class LanguageManager {
    constructor() {
        this.currentLanguage = localStorage.getItem('language') || localStorage.getItem('selectedLanguage') || 'en';
        this.translations = {};
        this.loadedLanguages = new Set();
        console.log('LanguageManager initialized with language:', this.currentLanguage);
    }
    
    async loadLanguage(lang) {
        if (this.loadedLanguages.has(lang)) {
            console.log(`Language ${lang} already loaded`);
            return true;
        }
        
        try {
            // Try multiple possible paths for language files
            const possiblePaths = [
                `languages/${lang}.json`,           // Current directory
                `./languages/${lang}.json`,         // Explicit current directory
                `/languages/${lang}.json`,          // Root path
                `../languages/${lang}.json`         // Parent directory
            ];
            
            let response = null;
            let successPath = null;
            
            for (const path of possiblePaths) {
                try {
                    console.log(`Trying to load language file: ${path}`);
                    response = await fetch(path);
                    if (response.ok) {
                        successPath = path;
                        break;
                    }
                } catch (e) {
                    console.log(`Failed to load from ${path}:`, e.message);
                    continue;
                }
            }
            
            if (!response || !response.ok) {
                throw new Error(`Could not load language file for ${lang} from any path`);
            }
            
            const data = await response.json();
            this.translations[lang] = data;
            this.loadedLanguages.add(lang);
            console.log(`✅ Language ${lang} loaded successfully from ${successPath}`);
            return true;
        } catch (error) {
            console.error(`Error loading language ${lang}:`, error);
            
            // Fallback: Use English as default if available
            if (lang !== 'en' && this.loadedLanguages.has('en')) {
                console.log(`Using English as fallback for ${lang}`);
                this.translations[lang] = this.translations['en'];
                return true;
            }
            
            // Ultimate fallback: Create minimal translations
            console.log(`Creating minimal fallback translations for ${lang}`);
            this.translations[lang] = {
                'appName': 'AgriAdvisor',
                'loading': 'Loading...',
                'error': 'Error',
                'login': 'Login',
                'register': 'Register',
                'home': 'Home',
                'dashboard': 'Dashboard'
            };
            this.loadedLanguages.add(lang);
            return true;
        }
    }
    
    async setLanguage(lang) {
        console.log('Setting language to:', lang);
        
        // Load language if not already loaded
        if (!this.loadedLanguages.has(lang)) {
            const loaded = await this.loadLanguage(lang);
            if (!loaded) {
                console.error('Failed to load language:', lang);
                return;
            }
        }
        
        this.currentLanguage = lang;
        localStorage.setItem('language', lang);
        this.applyTranslations();
        console.log('Language changed to:', lang);
    }
    
    getLanguage() {
        return this.currentLanguage;
    }
    
    translate(key) {
        const langTranslations = this.translations[this.currentLanguage];
        if (!langTranslations) {
            console.warn('Translations not loaded for language:', this.currentLanguage);
            return key;
        }
        
        const translation = langTranslations[key];
        if (!translation) {
            console.warn('Translation missing for key:', key, 'in language:', this.currentLanguage);
            // Fallback to English
            return this.translations['en']?.[key] || key;
        }
        return translation;
    }
    
    applyTranslations() {
        console.log('Applying translations for language:', this.currentLanguage);
        
        // Translate text content with data-translate attribute
        document.querySelectorAll('[data-translate]').forEach(element => {
            const key = element.getAttribute('data-translate');
            const translation = this.translate(key);
            if (translation && translation !== key) {
                // Preserve HTML structure if element has children
                if (element.children.length === 0) {
                    element.textContent = translation;
                } else {
                    // For elements with children, only update text nodes
                    const textNode = Array.from(element.childNodes).find(node => node.nodeType === 3);
                    if (textNode) {
                        textNode.textContent = translation;
                    }
                }
            }
        });
        
        // Translate placeholders
        document.querySelectorAll('[data-translate-placeholder]').forEach(element => {
            const key = element.getAttribute('data-translate-placeholder');
            const translation = this.translate(key);
            if (translation && translation !== key) {
                element.placeholder = translation;
            }
        });
        
        // Translate titles
        document.querySelectorAll('[data-translate-title]').forEach(element => {
            const key = element.getAttribute('data-translate-title');
            const translation = this.translate(key);
            if (translation && translation !== key) {
                element.title = translation;
            }
        });
        
        // SMART AUTO-TRANSLATION: Match English text to translation keys
        if (this.currentLanguage !== 'en' && this.translations['en']) {
            this.autoTranslate();
        }
        
        // Update language selector if exists
        const selector = document.getElementById('languageSelector');
        if (selector) {
            selector.value = this.currentLanguage;
        }

        // Update active state of premium language buttons (.lang-btn)
        document.querySelectorAll('.lang-btn').forEach(btn => {
            btn.classList.remove('active');
            // Check if button ID matches current language (e.g., lang-en, lang-hi)
            if (btn.id === `lang-${this.currentLanguage}`) {
                btn.classList.add('active');
            }
        });

        // Special handling for AgriAdvisor specific UI (prefixes/icons)
        this.handleAgriAdvisorUI();
        
        console.log('✅ Translations applied successfully');
    }

    handleAgriAdvisorUI() {
        // Preserving "Login Required" prefix 🔒
        document.querySelectorAll('[data-translate="loginRequiredLabel"]').forEach(el => {
            if (!el.textContent.includes('🔒')) {
                el.textContent = '🔒 ' + el.textContent;
            }
        });

        // Preserving "Free Access" prefix ✓ or icon
        document.querySelectorAll('[data-translate="freeAccessLabel"]').forEach(el => {
            if (!el.textContent.includes('✓')) {
                el.textContent = '✓ ' + el.textContent;
            }
        });

        // Handling arrows → for CTA buttons
        const ctaKeys = ['clickToAccess', 'clickToOpen', 'loginNow', 'explore'];
        ctaKeys.forEach(key => {
            document.querySelectorAll(`[data-translate="${key}"]`).forEach(el => {
                if (!el.textContent.includes('→')) {
                    el.textContent = el.textContent + ' →';
                }
            });
        });
    }
    
    autoTranslate() {
        // Create reverse mapping: English text -> translation key
        const englishToKey = {};
        const enTranslations = this.translations['en'];
        
        if (!enTranslations) {
            console.warn('English translations not loaded, skipping auto-translate');
            return;
        }
        
        for (const key in enTranslations) {
            const englishText = enTranslations[key].toLowerCase().trim();
            englishToKey[englishText] = key;
        }
        
        // Find all text nodes and translate them
        const walker = document.createTreeWalker(
            document.body,
            NodeFilter.SHOW_TEXT,
            {
                acceptNode: function(node) {
                    // Skip script, style, and already translated elements
                    const parent = node.parentElement;
                    if (!parent) return NodeFilter.FILTER_REJECT;
                    
                    const tagName = parent.tagName.toLowerCase();
                    if (tagName === 'script' || tagName === 'style' || tagName === 'noscript') {
                        return NodeFilter.FILTER_REJECT;
                    }
                    
                    // Skip if parent has data-translate (already handled)
                    if (parent.hasAttribute('data-translate')) {
                        return NodeFilter.FILTER_REJECT;
                    }
                    
                    // Skip if any ancestor has data-no-translate
                    if (parent.closest('[data-no-translate]')) {
                        return NodeFilter.FILTER_REJECT;
                    }
                    
                    // Skip if text is just whitespace
                    if (!node.textContent.trim()) {
                        return NodeFilter.FILTER_REJECT;
                    }
                    
                    return NodeFilter.FILTER_ACCEPT;
                }
            }
        );
        
        const nodesToTranslate = [];
        let node;
        while (node = walker.nextNode()) {
            nodesToTranslate.push(node);
        }
        
        // Translate collected nodes
        nodesToTranslate.forEach(textNode => {
            const originalText = textNode.textContent.trim();
            const lowerText = originalText.toLowerCase();
            
            // Check if we have a translation for this text
            if (englishToKey[lowerText]) {
                const key = englishToKey[lowerText];
                const translation = this.translate(key);
                if (translation && translation !== originalText) {
                    // Preserve leading/trailing whitespace
                    const leadingSpace = textNode.textContent.match(/^\s*/)[0];
                    const trailingSpace = textNode.textContent.match(/\s*$/)[0];
                    textNode.textContent = leadingSpace + translation + trailingSpace;
                }
            }
        });
        
        console.log('✅ Auto-translation completed');
    }
    
    async initLanguageSelector() {
        const selector = document.getElementById('languageSelector');
        if (selector) {
            selector.value = this.currentLanguage;
            selector.addEventListener('change', async (e) => {
                console.log('Language selector changed to:', e.target.value);
                await this.setLanguage(e.target.value);
            });
            console.log('Language selector initialized');
        }
    }
    
    async init() {
        try {
            console.log('Initializing language system...');
            
            // Load English first (always needed for fallback and auto-translate)
            const englishLoaded = await this.loadLanguage('en');
            if (!englishLoaded) {
                console.warn('Failed to load English language file, using minimal fallback');
            }
            
            // Load current language if not English
            if (this.currentLanguage !== 'en') {
                const currentLoaded = await this.loadLanguage(this.currentLanguage);
                if (!currentLoaded) {
                    console.warn(`Failed to load ${this.currentLanguage} language file, falling back to English`);
                    this.currentLanguage = 'en';
                }
            }
            
            // Apply translations
            this.applyTranslations();
            this.initLanguageSelector();
            
            console.log('✅ Language system initialized successfully');
        } catch (error) {
            console.error('❌ Error initializing language system:', error);
            // Continue anyway with minimal functionality
            this.applyTranslations();
            this.initLanguageSelector();
        }
    }
}

// Create global instance
const languageManager = new LanguageManager();

// Auto-initialize when DOM is loaded
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', async () => {
        try {
            console.log('DOM loaded, initializing language system');
            await languageManager.init();
        } catch (error) {
            console.error('Error during DOM initialization:', error);
        }
    });
} else {
    // DOM already loaded
    console.log('DOM already loaded, initializing language system immediately');
    setTimeout(async () => {
        try {
            await languageManager.init();
        } catch (error) {
            console.error('Error during immediate initialization:', error);
        }
    }, 100); // Small delay to ensure all scripts are loaded
}

// Also apply translations when page becomes visible (for cached pages)
document.addEventListener('visibilitychange', () => {
    if (!document.hidden) {
        try {
            languageManager.applyTranslations();
        } catch (error) {
            console.error('Error applying translations on visibility change:', error);
        }
    }
});

// Apply translations after a short delay to catch dynamically loaded content
setTimeout(() => {
    languageManager.applyTranslations();
}, 500);

// Expose for backward compatibility
function changeLanguage(lang) {
    if (lang) {
        // Called with a language code directly (from buttons/icons)
        languageManager.setLanguage(lang);
        // Also update the dropdown selector if it exists
        const selector = document.getElementById('languageSelector');
        if (selector) {
            selector.value = lang;
        }
    } else {
        // Called without argument (from dropdown change event)
        const selector = document.getElementById('languageSelector');
        if (selector) {
            languageManager.setLanguage(selector.value);
        }
    }
}

function applyTranslations() {
    languageManager.applyTranslations();
}

// Global function to reapply translations (useful after dynamic content loads)
window.reapplyTranslations = function() {
    languageManager.applyTranslations();
};

// Expose languageManager globally for debugging
window.languageManager = languageManager;
