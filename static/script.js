// ============================================
// THEME MANAGEMENT
// ============================================
function initTheme() {
  const savedTheme = localStorage.getItem("theme") || "light";
  document.documentElement.setAttribute("data-theme", savedTheme);
  updateThemeIcon(savedTheme);
}

function toggleTheme() {
  const currentTheme = document.documentElement.getAttribute("data-theme");
  const newTheme = currentTheme === "dark" ? "light" : "dark";

  document.documentElement.setAttribute("data-theme", newTheme);
  localStorage.setItem("theme", newTheme);
  updateThemeIcon(newTheme);
}

function updateThemeIcon(theme) {
  const themeToggle = document.getElementById("theme-toggle");
  if (themeToggle) {
    themeToggle.textContent = theme === "dark" ? "☀️" : "🌙";
  }
}

// ============================================
// PROGRESS SLIDER
// ============================================
function updateProgressValue(value) {
  const progressValue = document.getElementById("progress-value");
  if (progressValue) {
    progressValue.textContent = value + "%";
  }
}

// ============================================
// FORM VALIDATION
// ============================================
function validateForm(formId) {
  const form = document.getElementById(formId);
  if (!form) return true;

  const title = form.querySelector('input[name="title"]');
  if (title && !title.value.trim()) {
    alert("Title is required");
    title.focus();
    return false;
  }

  return true;
}

// ============================================
// DELETE CONFIRMATION
// ============================================
function confirmDelete(assignmentTitle) {
  return confirm(`Are you sure you want to delete "${assignmentTitle}"?`);
}

// ============================================
// PRIORITY COLOR PREVIEW
// ============================================
function updatePriorityPreview(priority) {
  const preview = document.getElementById("priority-preview");
  if (!preview) return;

  preview.className = "badge";
  switch (priority) {
    case "high":
      preview.className += " priority-high";
      preview.textContent = "High Priority";
      break;
    case "medium":
      preview.className += " priority-medium";
      preview.textContent = "Medium Priority";
      break;
    case "low":
      preview.className += " priority-low";
      preview.textContent = "Low Priority";
      break;
    default:
      preview.textContent = "Select Priority";
  }
}

// ============================================
// STATUS COLOR PREVIEW
// ============================================
function updateStatusPreview(status) {
  const preview = document.getElementById("status-preview");
  if (!preview) return;

  preview.className = "badge";
  switch (status) {
    case "pending":
      preview.className += " warn";
      preview.textContent = "Pending";
      break;
    case "in_progress":
      preview.className += " info";
      preview.textContent = "In Progress";
      break;
    case "completed":
      preview.className += " success";
      preview.textContent = "Completed";
      break;
    default:
      preview.textContent = "Select Status";
  }
}

// ============================================
// ANIMATIONS
// ============================================
function animateOnScroll() {
  const elements = document.querySelectorAll(".fade-in");

  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.style.opacity = "1";
        entry.target.style.transform = "translateY(0)";
      }
    });
  });

  elements.forEach((el) => {
    el.style.opacity = "0";
    el.style.transform = "translateY(20px)";
    observer.observe(el);
  });
}

// ============================================
// FILE UPLOAD PREVIEW
// ============================================
function handleFileSelect(input) {
  const fileName = document.getElementById("file-name");
  if (!fileName) return;

  if (input.files && input.files[0]) {
    const file = input.files[0];
    const fileSize = (file.size / 1024 / 1024).toFixed(2); // MB
    fileName.textContent = `${file.name} (${fileSize} MB)`;
    fileName.style.color = "var(--color-success)";
  } else {
    fileName.textContent = "No file selected";
    fileName.style.color = "var(--text-secondary)";
  }
}

// ============================================
// INITIALIZE ON PAGE LOAD
// ============================================
document.addEventListener("DOMContentLoaded", function () {
  // Initialize theme
  initTheme();

  // Add theme toggle listener
  const themeToggle = document.getElementById("theme-toggle");
  if (themeToggle) {
    themeToggle.addEventListener("click", toggleTheme);
  }

  // Add progress slider listener
  const progressSlider = document.getElementById("progress-slider");
  if (progressSlider) {
    progressSlider.addEventListener("input", function () {
      updateProgressValue(this.value);
    });
    // Initialize value
    updateProgressValue(progressSlider.value);
  }

  // Add priority selector listener
  const prioritySelect = document.querySelector('select[name="priority"]');
  if (prioritySelect) {
    prioritySelect.addEventListener("change", function () {
      updatePriorityPreview(this.value);
    });
    // Initialize preview
    updatePriorityPreview(prioritySelect.value);
  }

  // Add status selector listener
  const statusSelect = document.querySelector('select[name="status"]');
  if (statusSelect) {
    statusSelect.addEventListener("change", function () {
      updateStatusPreview(this.value);
    });
    // Initialize preview
    updateStatusPreview(statusSelect.value);
  }

  // Add file input listener
  const fileInput = document.querySelector('input[type="file"]');
  if (fileInput) {
    fileInput.addEventListener("change", function () {
      handleFileSelect(this);
    });
  }

  // Animate elements on scroll
  animateOnScroll();

  // Add smooth scroll to top button (if exists)
  const scrollTopBtn = document.getElementById("scroll-top");
  if (scrollTopBtn) {
    window.addEventListener("scroll", function () {
      if (window.pageYOffset > 300) {
        scrollTopBtn.style.display = "block";
      } else {
        scrollTopBtn.style.display = "none";
      }
    });

    scrollTopBtn.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }
});

// ============================================
// UTILITY FUNCTIONS
// ============================================
function formatDate(dateString) {
  if (!dateString) return "";
  const date = new Date(dateString);
  return date.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function isOverdue(dueDate) {
  if (!dueDate) return false;
  return new Date(dueDate) < new Date();
}
