async function updateAuthUI(){
    try{
        const res = await fetch('/api/me');
        const user = await res.json();
        const loginBtn = document.getElementById('loginBtn');
        const logoutBtn = document.getElementById('logoutBtn');
        const badge = document.getElementById('userBadge');

        if (user.authenticated) {
            if (loginBtn) loginBtn.style.display = 'none';
            if (badge) badge.textContent = `Здравствуйте, ${user.first_name} ${user.last_name}`;
            if (logoutBtn) logoutBtn.style.display = '';
        } else {
            if (loginBtn) loginBtn.style.display = '';
            if (logoutBtn) logoutBtn.style.display = 'none';
            if (badge) badge.textContent = '';
        }
    } catch(e){
        console.error(e);
    }
}

document.addEventListener('DOMContentLoaded', updateAuthUI);


if (document.getElementById('logoutBtn')) {
    document.getElementById('logoutBtn').addEventListener('click', async () => {
        await fetch('/logout');
        updateAuthUI();
        window.location.reload();
    });
}