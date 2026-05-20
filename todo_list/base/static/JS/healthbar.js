var maxHealth = 100;
var currentHealth = maxHealth;
var totalDamage = 0;

function updateHealthBar() {
    var healthBar = document.getElementById('health');
    var damageBar = document.getElementById('damage');
    var healthPercentage = (currentHealth / maxHealth) * 100;
    var damagePercentage = (totalDamage / maxHealth) * 100;

    healthBar.style.width = healthPercentage + '%';
    damageBar.style.width = damagePercentage + '%';
}

function receiveDamage(damage) {
    totalDamage += damage;
    currentHealth = Math.max(0, maxHealth - totalDamage);
    updateHealthBar();
}

// Initial update
updateHealthBar();