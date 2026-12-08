class phoenixops_web::service {

  service { 'nginx':
    ensure => running,
    enable => true,
  }

}
