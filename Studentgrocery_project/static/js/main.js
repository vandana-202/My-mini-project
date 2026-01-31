$(document).ready(function(){
  $("#search").on("keyup", function() {
    var value = $(this).val().toLowerCase();
    $(".product-card").filter(function() {
      $(this).toggle($(this).attr("data-name").toLowerCase().indexOf(value) > -1)
    });
  });
});
