async function loadPatients() {
    const res = await fetch('/api/patients');
    const patients = await res.json();
    const table = document.getElementById('patientTable');
    table.innerHTML = '';
    patients.forEach(p => {
        table.innerHTML += `<tr>
            <td><strong>${p.vollname}</strong></td>
            <td>${p.geburtsdatum || '-'}</td>
            <td>${p.diagnose || '-'}</td>
            <td><span class="badge">${p.anzahl_dokumente}</span></td>
            <td class="actions">
                <button onclick='editPatient(${JSON.stringify(p)})'>Bearbeiten</button>
                <button class="danger" onclick="deletePatient(${p.id})">Löschen</button>
            </td>
        </tr>`;
    });
}

function editPatient(p) {
    document.getElementById('patientId').value = p.id;
    document.getElementById('vorname').value = p.vorname;
    document.getElementById('nachname').value = p.nachname;
    document.getElementById('geburtsdatum').value = p.geburtsdatum || '';
    document.getElementById('diagnose').value = p.diagnose || '';
    document.getElementById('notiz').value = p.notiz || '';
    window.scrollTo({top: 0, behavior: 'smooth'});
}

function resetPatientForm() {
    document.getElementById('patientForm').reset();
    document.getElementById('patientId').value = '';
}

document.getElementById('patientForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('patientId').value;
    const payload = {
        vorname: document.getElementById('vorname').value,
        nachname: document.getElementById('nachname').value,
        geburtsdatum: document.getElementById('geburtsdatum').value,
        diagnose: document.getElementById('diagnose').value,
        notiz: document.getElementById('notiz').value
    };
    await fetch(id ? `/api/patients/${id}` : '/api/patients', {
        method: id ? 'PUT' : 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(payload)
    });
    resetPatientForm();
    loadPatients();
});

async function deletePatient(id) {
    if (!confirm('Patientenfall wirklich löschen? Zugeordnete Dokumente werden ebenfalls gelöscht.')) return;
    await fetch(`/api/patients/${id}`, {method: 'DELETE'});
    loadPatients();
}

loadPatients();
