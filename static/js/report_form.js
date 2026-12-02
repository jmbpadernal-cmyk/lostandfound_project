const input = document.getElementById('id_image');
const text = document.getElementById('dropzone-text');
const preview = document.getElementById('image-preview');

input.addEventListener('change', () => {
  const file = input.files[0];
  if (!file) {
    text.textContent = 'Click here to choose an image';
    preview.classList.add('d-none');
    return;
  }
  text.textContent = file.name;
  preview.src = URL.createObjectURL(file);
  preview.classList.remove('d-none');
});