async function loadPatientsForSelect() {
    const res = await fetch('/api/patients');
    const patients = await res.json();
    const select = document.getElementById('patient_id');
    select.innerHTML = '<option value="">Bitte auswählen</option>';
    patients.forEach(p => select.innerHTML += `<option value="${p.id}">${p.vollname}</option>`);
}

async function loadDocuments() {
    const search = document.getElementById('search').value;
    const category = document.getElementById('filterCategory').value;
    const res = await fetch(`/api/documents?search=${encodeURIComponent(search)}&category=${encodeURIComponent(category)}`);
    const docs = await res.json();
    const table = document.getElementById('documentTable');
    table.innerHTML = '';
    docs.forEach(d => {
        const fileLink = d.dateiname ? `<a href="/uploads/${d.dateiname}" target="_blank">${d.original_dateiname}</a>` : '-';
        table.innerHTML += `<tr>
            <td><strong>${d.titel}</strong><br><span class="muted">${d.erstellt_am}</span></td>
            <td><span class="badge">${d.kategorie}</span></td>
            <td>${d.patient_name}</td>
            <td>${fileLink}</td>
            <td class="actions">
                <button onclick='editDocument(${JSON.stringify(d)})'>Bearbeiten</button>
                <button class="danger" onclick="deleteDocument(${d.id})">Löschen</button>
            </td>
        </tr>`;
    });
}

function editDocument(d) {
    document.getElementById('documentId').value = d.id;
    document.getElementById('titel').value = d.titel;
    document.getElementById('inhalt').value = d.inhalt || '';
    document.getElementById('kategorie').value = d.kategorie;
    document.getElementById('patient_id').value = d.patient_id;
    window.scrollTo({top: 0, behavior: 'smooth'});
}

function resetDocumentForm() {
    document.getElementById('documentForm').reset();
    document.getElementById('documentId').value = '';
}

document.getElementById('documentForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('documentId').value;
    const formData = new FormData();
    formData.append('titel', document.getElementById('titel').value);
    formData.append('inhalt', document.getElementById('inhalt').value);
    formData.append('kategorie', document.getElementById('kategorie').value);
    formData.append('patient_id', document.getElementById('patient_id').value);
    const file = document.getElementById('file').files[0];
    if (file) formData.append('file', file);

    await fetch(id ? `/api/documents/${id}` : '/api/documents', {
        method: id ? 'PUT' : 'POST',
        body: formData
    });
    resetDocumentForm();
    loadDocuments();
});

async function deleteDocument(id) {
    if (!confirm('Dokument wirklich löschen?')) return;
    await fetch(`/api/documents/${id}`, {method: 'DELETE'});
    loadDocuments();
}

loadPatientsForSelect();
loadDocuments();
